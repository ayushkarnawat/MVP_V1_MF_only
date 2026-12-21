import uuid
import threading
import time
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models.enums import (
    CostSource,
    ImportStatus,
    PlanType,
    Relationship,
    SchemeSource,
    TransactionOrigin,
    TransactionType,
)
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.dashboard.holdings import _process_folio_lots, compute_holdings, invalidate_holdings_cache
from app.services.dashboard.holdings import _holdings_cache, _holdings_cache_lock, _HoldingsCacheEntry, peek_cached_holdings


def test_peek_cached_holdings_returns_none_when_cold():
    assert peek_cached_holdings([uuid.uuid4()]) is None


def test_peek_cached_holdings_returns_rows_without_removing_them():
    member_id = uuid.uuid4()
    key = ((member_id,), date.today(), None, False)
    with _holdings_cache_lock:
        _holdings_cache[key] = _HoldingsCacheEntry(rows=["sentinel"], cached_at=time.monotonic())
    try:
        assert peek_cached_holdings([member_id]) == ["sentinel"]
        assert key in _holdings_cache
    finally:
        invalidate_holdings_cache(member_id)


def test_peek_cached_holdings_does_not_evict_expired_entry():
    member_id = uuid.uuid4()
    key = ((member_id,), date.today(), None, False)
    entry = _HoldingsCacheEntry(rows=[], cached_at=time.monotonic() - 3600)
    with _holdings_cache_lock:
        _holdings_cache[key] = entry
    try:
        assert peek_cached_holdings([member_id]) is None
        assert _holdings_cache[key] is entry
    finally:
        invalidate_holdings_cache(member_id)


def _txn(type_, on_date, amount, units, nav) -> Transaction:
    return Transaction(
        id=uuid.uuid4(), folio_id=uuid.uuid4(), import_id=uuid.uuid4(),
        type=type_, date=on_date, amount=amount, units=units, nav=nav,
    )


def test_process_folio_lots_simple_purchase_no_redemption():
    transactions = [
        _txn(TransactionType.PURCHASE, date(2024, 1, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000")),
    ]
    units_held, cost_basis, realized_gain = _process_folio_lots(transactions)
    assert units_held == Decimal("100.000")
    assert cost_basis == Decimal("5000.00")
    assert realized_gain == Decimal("0")


def test_process_folio_lots_counts_opening_balance():
    txns = [
        _txn(TransactionType.OPENING_BALANCE, date(2016, 1, 1), Decimal("512000.00"), Decimal("7251.691"), Decimal("70.6040")),
        _txn(TransactionType.REDEMPTION, date(2020, 1, 1), Decimal("100000.00"), Decimal("1000.000"), Decimal("100.0000")),
    ]
    units, cost, realized = _process_folio_lots(txns)
    assert units == Decimal("6251.691")
    assert cost == Decimal("6251.691") * Decimal("70.6040")
    assert realized == Decimal("1000.000") * (Decimal("100.0000") - Decimal("70.6040"))


def test_compute_holdings_exposes_cas_opening_lot():
    import asyncio
    db = _session()
    member = _household_member(db)
    folio = _folio(db, member, _scheme(db))
    opening = _persisted_txn(db, folio, TransactionType.OPENING_BALANCE, date(2016, 1, 1),
                             Decimal("512000.00"), Decimal("7251.691"), Decimal("70.6042"))
    opening.origin, opening.cost_source = TransactionOrigin.CAS_OPENING, CostSource.CAS_COST
    db.commit()
    with patch("app.services.dashboard.holdings.get_navs_on_or_before", new=_mock_nav_batch(None)):
        [row] = asyncio.run(compute_holdings(db, [member.id]))
    assert row.opening_lot.model_dump() == {
        "units": "7251.691", "since": date(2016, 1, 1), "cost_source": "cas_cost",
    }


def test_process_folio_lots_fifo_partial_redemption_across_two_lots():
    """Known-answer test, hand-computed: lot A (100u @ NAV 50), lot B
    (200u @ NAV 60). Redeem 150u @ NAV 80 — FIFO consumes all of A (100u)
    then 50u from B.
    Expected realized_gain = 100*(80-50) + 50*(80-60) = 3000 + 1000 = 4000.
    Expected remaining: lot B has 150u left @ NAV 60 -> cost_basis = 9000,
    units_held = 150."""
    transactions = [
        _txn(TransactionType.PURCHASE, date(2024, 1, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000")),
        _txn(TransactionType.PURCHASE, date(2024, 6, 1), Decimal("12000.00"), Decimal("200.000"), Decimal("60.0000")),
        _txn(TransactionType.REDEMPTION, date(2024, 9, 1), Decimal("12000.00"), Decimal("150.000"), Decimal("80.0000")),
    ]
    units_held, cost_basis, realized_gain = _process_folio_lots(transactions)
    assert units_held == Decimal("150.000")
    assert cost_basis == Decimal("9000.00")
    assert realized_gain == Decimal("4000.00")


def test_process_folio_lots_full_redemption_leaves_zero_units():
    transactions = [
        _txn(TransactionType.PURCHASE, date(2024, 1, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000")),
        _txn(TransactionType.REDEMPTION, date(2024, 3, 1), Decimal("6000.00"), Decimal("100.000"), Decimal("60.0000")),
    ]
    units_held, cost_basis, realized_gain = _process_folio_lots(transactions)
    assert units_held == Decimal("0")
    assert cost_basis == Decimal("0")
    assert realized_gain == Decimal("1000.00")


def test_process_folio_lots_dividend_payout_has_no_effect_on_units():
    transactions = [
        _txn(TransactionType.PURCHASE, date(2024, 1, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000")),
        _txn(TransactionType.DIVIDEND_PAYOUT, date(2024, 4, 1), Decimal("200.00"), Decimal("0.000"), Decimal("52.0000")),
    ]
    units_held, cost_basis, realized_gain = _process_folio_lots(transactions)
    assert units_held == Decimal("100.000")
    assert cost_basis == Decimal("5000.00")
    assert realized_gain == Decimal("0")


def _session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(autoflush=False, bind=engine)()


def _household_member(db, name="Self"):
    user = User(id=uuid.uuid4(), phone_number=f"+9199999{uuid.uuid4().hex[:5]}", created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name=name, relationship=Relationship.SELF, created_at=datetime.now(timezone.utc))
    db.add(member)
    db.commit()
    return member


def _scheme(db, name="HDFC Flexi Cap Fund", amfi_code=None):
    scheme = Scheme(
        id=uuid.uuid4(), amfi_code=amfi_code or uuid.uuid4().hex[:6], isin="INF123", name=name,
        amc_name="HDFC AMC", sebi_category="Equity Scheme - Flexi Cap Fund",
    )
    db.add(scheme)
    db.commit()
    return scheme


def _folio(db, member, scheme, folio_number="123/45", plan_type=PlanType.DIRECT):
    folio = Folio(id=uuid.uuid4(), household_member_id=member.id, scheme_id=scheme.id, folio_number=folio_number, plan_type=plan_type)
    db.add(folio)
    db.commit()
    return folio


def _persisted_txn(db, folio, type_, on_date, amount, units, nav):
    txn = Transaction(
        id=uuid.uuid4(), folio_id=folio.id, import_id=uuid.uuid4(),
        type=type_, date=on_date, amount=amount, units=units, nav=nav,
    )
    db.add(txn)
    db.commit()
    return txn


def _mock_nav_batch(result):
    async def lookup(_db, scheme_date_pairs, *, allow_stale_today=False):
        return {scheme.id: result for scheme, _ in scheme_date_pairs}

    return AsyncMock(side_effect=lookup)


def _stored_holdings(db, *, days_old=0):
    member = _household_member(db)
    imported = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED,
                      uploaded_at=datetime.now(timezone.utc))
    db.add(imported)
    db.commit()
    schemes = [_scheme(db, name=name) for name in ("Fund A", "Fund B")]
    for index, scheme in enumerate(schemes):
        folio = _folio(db, member, scheme, folio_number=f"HB1-{index}")
        db.add(Transaction(folio_id=folio.id, import_id=imported.id,
                           type=TransactionType.PURCHASE, date=date(2024, 1, 1),
                           amount=Decimal("5000"), units=Decimal("100"), nav=Decimal("50")))
        db.add(NavHistory(scheme_id=scheme.id, date=date.today() - timedelta(days=days_old), nav=Decimal("60")))
    db.commit()
    return member, schemes


def test_scheme_filter_returns_only_requested_schemes(db_session):
    import asyncio
    from app.services.dashboard import nav

    member, (wanted, other) = _stored_holdings(db_session)
    loaded_folios = []

    @event.listens_for(db_session, "loaded_as_persistent")
    def record_transaction(_session, instance):
        if isinstance(instance, Transaction):
            loaded_folios.append(instance.folio_id)

    with patch.object(nav, "_latest_cached_on_or_before", wraps=nav._latest_cached_on_or_before) as lookup, \
         patch.object(nav, "_fetch_nav_history", new=AsyncMock(side_effect=AssertionError("unexpected fetch"))):
        [row] = asyncio.run(compute_holdings(db_session, [member.id], scheme_ids=frozenset({wanted.id})))
    assert row.scheme_id == str(wanted.id)
    assert [call.args[1] for call in lookup.call_args_list] == [wanted.id]
    assert loaded_folios == [db_session.query(Folio).filter(Folio.scheme_id == wanted.id).one().id]


def test_filtered_and_unfiltered_cache_entries_do_not_collide(db_session):
    import asyncio

    member, schemes = _stored_holdings(db_session)
    with patch("app.services.dashboard.nav._fetch_nav_history", new=AsyncMock(side_effect=AssertionError("unexpected fetch"))):
        all_rows = asyncio.run(compute_holdings(db_session, [member.id]))
        [filtered] = asyncio.run(compute_holdings(db_session, [member.id], scheme_ids=frozenset({schemes[0].id})))
        again = asyncio.run(compute_holdings(db_session, [member.id]))
    assert {row.scheme_id for row in all_rows} == {str(s.id) for s in schemes}
    assert filtered.scheme_id == str(schemes[0].id)
    assert again == all_rows


def test_unfiltered_default_behaviour_unchanged(db_session):
    import asyncio

    member, schemes = _stored_holdings(db_session)
    with patch("app.services.dashboard.nav._fetch_nav_history", new=AsyncMock(side_effect=AssertionError("unexpected fetch"))):
        rows = asyncio.run(compute_holdings(db_session, [member.id]))
        explicit = asyncio.run(compute_holdings(db_session, [member.id], scheme_ids=None, allow_stale_today=False))
    assert explicit == rows
    assert {row.scheme_id for row in rows} == {str(s.id) for s in schemes}
    for row in rows:
        assert Decimal(row.units_held) == Decimal("100")
        assert Decimal(row.amount_invested) == Decimal("5000")
        assert Decimal(row.current_value) == Decimal("6000")
        assert Decimal(row.unrealized_gain) == Decimal("1000")
        assert row.current_nav_date == date.today()


def test_allow_stale_today_never_fetches(db_session):
    import asyncio

    member, schemes = _stored_holdings(db_session, days_old=1)
    with patch("app.services.dashboard.nav._fetch_nav_history", new=AsyncMock(side_effect=AssertionError("unexpected fetch"))):
        rows = asyncio.run(compute_holdings(db_session, [member.id], allow_stale_today=True))
    assert len(rows) == 2
    for row in rows:
        assert Decimal(row.current_nav) == Decimal("60")
        assert Decimal(row.current_value) == Decimal("6000")
        assert row.current_nav_date == date.today() - timedelta(days=1)


def test_stored_only_never_fetches_even_when_a_fund_has_no_stored_price(db_session):
    import asyncio

    member, schemes = _stored_holdings(db_session, days_old=1)
    db_session.query(NavHistory).filter(NavHistory.scheme_id == schemes[1].id).delete()
    db_session.commit()
    with patch("app.services.dashboard.nav._fetch_nav_history", new=AsyncMock(side_effect=AssertionError("unexpected fetch"))):
        rows = asyncio.run(compute_holdings(db_session, [member.id], allow_stale_today=True, stored_only=True))
    by_scheme = {row.scheme_id: row for row in rows}
    assert by_scheme[str(schemes[1].id)].nav_unavailable is True
    assert by_scheme[str(schemes[0].id)].current_nav_date == date.today() - timedelta(days=1)
    assert db_session.query(NavHistory).filter(NavHistory.scheme_id == schemes[1].id).count() == 0


def test_stored_only_result_never_serves_or_is_served_by_a_call_that_may_fetch(db_session):
    import asyncio

    member, schemes = _stored_holdings(db_session, days_old=1)
    db_session.query(NavHistory).filter(NavHistory.scheme_id == schemes[1].id).delete()
    db_session.commit()
    with patch("app.services.dashboard.nav._fetch_nav_history", new=AsyncMock(return_value=[(date.today(), Decimal("70"))])) as fetch:
        stored = asyncio.run(compute_holdings(db_session, [member.id], allow_stale_today=True, stored_only=True))
        fetch.assert_not_awaited()
        may_fetch = asyncio.run(compute_holdings(db_session, [member.id], allow_stale_today=True))
    assert any(row.nav_unavailable for row in stored)
    assert not any(row.nav_unavailable for row in may_fetch)
    fetch.assert_awaited()


def test_default_still_fetches_when_today_row_missing(db_session):
    import asyncio

    member, schemes = _stored_holdings(db_session, days_old=1)
    with patch("app.services.dashboard.nav._fetch_nav_history", new=AsyncMock(return_value=[(date.today(), Decimal("70"))])) as fetch:
        [row] = asyncio.run(compute_holdings(db_session, [member.id], scheme_ids=frozenset({schemes[0].id})))
    fetch.assert_awaited_once_with(schemes[0].amfi_code)
    assert Decimal(row.current_value) == Decimal("7000")
    assert row.current_nav_date == date.today()


def test_stale_allowed_result_does_not_serve_a_strict_call(db_session):
    import asyncio

    member, schemes = _stored_holdings(db_session, days_old=1)
    with patch("app.services.dashboard.nav._fetch_nav_history", new=AsyncMock(return_value=[(date.today(), Decimal("70"))])) as fetch:
        stale = asyncio.run(compute_holdings(db_session, [member.id], allow_stale_today=True))
        fetch.assert_not_awaited()
        strict = asyncio.run(compute_holdings(db_session, [member.id]))
    assert fetch.await_count == 2
    assert all(row.current_nav_date == date.today() - timedelta(days=1) for row in stale)
    assert all(Decimal(row.current_value) == Decimal("7000") for row in strict)


def test_invalidate_removes_filtered_and_stale_entries(db_session):
    import asyncio

    member, schemes = _stored_holdings(db_session)
    unrelated = uuid.uuid4()
    unrelated_key = ((unrelated,), date.today(), None, False)
    with _holdings_cache_lock:
        _holdings_cache[unrelated_key] = _HoldingsCacheEntry(rows=[], cached_at=time.monotonic())
    try:
        with patch("app.services.dashboard.nav._fetch_nav_history", new=AsyncMock(side_effect=AssertionError("unexpected fetch"))):
            for scheme_ids in (None, frozenset({schemes[0].id})):
                for stale in (False, True):
                    asyncio.run(compute_holdings(db_session, [member.id], scheme_ids=scheme_ids, allow_stale_today=stale))
        assert len([key for key in _holdings_cache if member.id in key[0]]) == 4
        invalidate_holdings_cache(member.id)
        assert not any(member.id in key[0] for key in _holdings_cache)
        assert unrelated_key in _holdings_cache
    finally:
        invalidate_holdings_cache(unrelated)


def test_peek_cached_holdings_reads_only_the_unfiltered_strict_entry(db_session):
    import asyncio

    member, schemes = _stored_holdings(db_session)
    with patch("app.services.dashboard.nav._fetch_nav_history", new=AsyncMock(side_effect=AssertionError("unexpected fetch"))):
        asyncio.run(compute_holdings(db_session, [member.id], scheme_ids=frozenset({schemes[0].id})))
        asyncio.run(compute_holdings(db_session, [member.id], allow_stale_today=True))
        assert peek_cached_holdings([member.id]) is None
        strict = asyncio.run(compute_holdings(db_session, [member.id]))
    assert peek_cached_holdings([member.id]) is strict
    assert len(strict) == 2


def test_empty_scheme_filter_returns_no_rows_or_transactions(db_session):
    import asyncio

    member, _ = _stored_holdings(db_session)
    with patch("app.services.dashboard.nav._fetch_nav_history", new=AsyncMock(side_effect=AssertionError("unexpected fetch"))):
        assert asyncio.run(compute_holdings(db_session, [member.id], scheme_ids=frozenset())) == []


def test_compatibility_seam_forwards_allow_stale_today(db_session):
    import asyncio
    from app.services.dashboard import nav

    member, schemes = _stored_holdings(db_session, days_old=1)
    with patch("app.services.dashboard.holdings.get_nav_on_or_before", new=AsyncMock(wraps=nav.get_nav_on_or_before)) as lookup, \
         patch.object(nav, "_fetch_nav_history", new=AsyncMock(side_effect=AssertionError("unexpected fetch"))):
        [row] = asyncio.run(compute_holdings(db_session, [member.id], scheme_ids=frozenset({schemes[0].id}), allow_stale_today=True))
    lookup.assert_awaited_once_with(db_session, schemes[0], date.today(), allow_stale_today=True)
    assert row.current_nav_date == date.today() - timedelta(days=1)
    assert Decimal(row.current_value) == Decimal("6000")


def test_compute_holdings_returns_current_value_and_gains_from_nav():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    folio = _folio(db, member, scheme)
    _persisted_txn(db, folio, TransactionType.PURCHASE, date(2024, 1, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"))

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch((Decimal("60.0000"), date(2024, 6, 1))),
    ), patch(
        "app.services.dashboard.holdings.get_previous_nav_from_cache",
        return_value=(Decimal("59.0000"), date(2024, 5, 31)),
    ):
        rows = asyncio.run(compute_holdings(db, [member.id]))

    assert len(rows) == 1
    row = rows[0]
    assert row.units_held == "100.000"
    assert Decimal(row.amount_invested) == Decimal("5000.00")
    assert Decimal(row.current_value) == Decimal("6000.00")  # 100 * 60
    assert Decimal(row.unrealized_gain) == Decimal("1000.00")  # 6000 - 5000
    assert Decimal(row.today_gain) == Decimal("100.00")  # (60-59) * 100
    assert row.plan_type == PlanType.DIRECT
    assert row.asset_class == "Equity"


def test_compute_holdings_carries_sebi_category_on_valued_and_nav_unavailable_rows():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    folio = _folio(db, member, scheme)
    _persisted_txn(
        db,
        folio,
        TransactionType.PURCHASE,
        date(2024, 1, 1),
        Decimal("5000.00"),
        Decimal("100.000"),
        Decimal("50.0000"),
    )

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch((Decimal("60.0000"), date.today())),
    ), patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None):
        [valued] = asyncio.run(compute_holdings(db, [member.id]))

    invalidate_holdings_cache(member.id)
    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch(None),
    ):
        [nav_unavailable] = asyncio.run(compute_holdings(db, [member.id]))

    assert valued.sebi_category == "Equity Scheme - Flexi Cap Fund"
    assert nav_unavailable.sebi_category == "Equity Scheme - Flexi Cap Fund"


def test_compute_holdings_preserves_empty_sebi_category():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    scheme.sebi_category = ""
    db.commit()
    folio = _folio(db, member, scheme)
    _persisted_txn(
        db,
        folio,
        TransactionType.PURCHASE,
        date(2024, 1, 1),
        Decimal("100"),
        Decimal("10"),
        Decimal("10"),
    )

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch((Decimal("12"), date.today())),
    ), patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None):
        [row] = asyncio.run(compute_holdings(db, [member.id]))

    assert row.sebi_category == scheme.sebi_category


def test_compute_holdings_preserves_cas_only_scheme_category():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    scheme.source = SchemeSource.CAS_ONLY
    scheme.sebi_category = "CAS statement category"
    db.commit()
    folio = _folio(db, member, scheme)
    _persisted_txn(
        db,
        folio,
        TransactionType.PURCHASE,
        date(2024, 1, 1),
        Decimal("100"),
        Decimal("10"),
        Decimal("10"),
    )

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch((Decimal("12"), date.today())),
    ), patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None):
        [row] = asyncio.run(compute_holdings(db, [member.id]))

    assert row.sebi_category == scheme.sebi_category


def test_existing_holding_fields_unchanged():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    folio = _folio(db, member, scheme)
    _persisted_txn(
        db,
        folio,
        TransactionType.PURCHASE,
        date(2024, 1, 1),
        Decimal("100"),
        Decimal("10"),
        Decimal("10"),
    )

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch((Decimal("12"), date.today())),
    ), patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None):
        [row] = asyncio.run(compute_holdings(db, [member.id]))

    dumped = row.model_dump(mode="json", exclude={"folios", "debt_type", "class_source", "low_confidence"})
    assert list(dumped)[-1] == "sebi_category"
    dumped.pop("sebi_category")
    assert dumped == {
        "status": "held",
        "maturity_date": None,
        "maturity_approximate": False,
        "segregation": None,
        "stale_nav": False,
        "price_from_statement": False,
        "scheme_id": str(scheme.id),
        "scheme_name": "HDFC Flexi Cap Fund",
        "amc_name": "HDFC AMC",
        "asset_class": "Equity",
        "household_member_id": str(member.id),
        "household_member_name": "Self",
        "plan_type": "direct",
        "plan_verified": False,
        "units_held": "10.000",
        "average_nav": "10.0000",
        "current_nav": "12",
        "current_nav_date": date.today().isoformat(),
        "amount_invested": "100.0000000",
        "current_value": "120.000",
        "current_profit_total": "20.0000000",
        "realized_gain": "0",
        "unrealized_gain": "20.0000000",
        "today_gain": "0.000",
        "nav_unavailable": False,
        "opening_lot": None,
    }


def test_compute_holdings_keeps_fifo_fields_when_nav_is_unavailable():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    folio = _folio(db, member, scheme)
    _persisted_txn(
        db,
        folio,
        TransactionType.PURCHASE,
        date(2024, 1, 1),
        Decimal("5000.00"),
        Decimal("100.000"),
        Decimal("50.0000"),
    )
    _persisted_txn(
        db,
        folio,
        TransactionType.REDEMPTION,
        date(2024, 3, 1),
        Decimal("1200.00"),
        Decimal("20.000"),
        Decimal("60.0000"),
    )

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch(None),
    ):
        rows = asyncio.run(compute_holdings(db, [member.id]))

    assert len(rows) == 1
    row = rows[0]
    assert row.nav_unavailable is True
    assert row.units_held == "80.000"
    assert row.average_nav == "50.0000"
    assert row.amount_invested == "4000.0000000"
    assert row.realized_gain == "200.0000000"
    assert row.current_nav is None
    assert row.current_nav_date is None
    assert row.current_value is None
    assert row.current_profit_total is None
    assert row.unrealized_gain is None
    assert row.today_gain is None


def test_compute_holdings_merges_two_folios_of_the_same_scheme():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    folio_a = _folio(db, member, scheme, folio_number="AAA")
    folio_b = _folio(db, member, scheme, folio_number="BBB")
    _persisted_txn(db, folio_a, TransactionType.PURCHASE, date(2024, 1, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"))
    _persisted_txn(db, folio_b, TransactionType.PURCHASE, date(2024, 2, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"))

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch((Decimal("60.0000"), date(2024, 6, 1))),
    ), patch(
        "app.services.dashboard.holdings.get_previous_nav_from_cache",
        return_value=None,
    ):
        rows = asyncio.run(compute_holdings(db, [member.id]))

    assert len(rows) == 1
    assert rows[0].units_held == "200.000"
    assert Decimal(rows[0].amount_invested) == Decimal("10000.00")


def test_compute_holdings_separates_direct_and_regular_folios_of_same_scheme():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    direct = _folio(db, member, scheme, folio_number="DIRECT", plan_type=PlanType.DIRECT)
    regular = _folio(db, member, scheme, folio_number="REGULAR", plan_type=PlanType.REGULAR)
    _persisted_txn(db, direct, TransactionType.PURCHASE, date(2024, 1, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"))
    _persisted_txn(db, regular, TransactionType.PURCHASE, date(2024, 2, 1), Decimal("3000.00"), Decimal("50.000"), Decimal("60.0000"))

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch((Decimal("70.0000"), date(2024, 6, 1))),
    ), patch(
        "app.services.dashboard.holdings.get_previous_nav_from_cache",
        return_value=None,
    ):
        rows = asyncio.run(compute_holdings(db, [member.id]))

    assert len(rows) == 2
    by_plan = {row.plan_type: row for row in rows}
    assert by_plan[PlanType.DIRECT].units_held == "100.000"
    assert Decimal(by_plan[PlanType.DIRECT].amount_invested) == Decimal("5000.00")
    assert by_plan[PlanType.REGULAR].units_held == "50.000"
    assert Decimal(by_plan[PlanType.REGULAR].amount_invested) == Decimal("3000.00")


def test_compute_holdings_drops_fully_redeemed_scheme():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    folio = _folio(db, member, scheme)
    _persisted_txn(db, folio, TransactionType.PURCHASE, date(2024, 1, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"))
    _persisted_txn(db, folio, TransactionType.REDEMPTION, date(2024, 3, 1), Decimal("6000.00"), Decimal("100.000"), Decimal("60.0000"))

    rows = asyncio.run(compute_holdings(db, [member.id]))
    assert rows == []


def test_compute_holdings_across_multiple_members_tags_each_row():
    import asyncio

    db = _session()
    member_a = _household_member(db, name="Mom")
    member_b = _household_member(db, name="Dad")
    scheme = _scheme(db)
    folio_a = _folio(db, member_a, scheme)
    folio_b = _folio(db, member_b, scheme)
    _persisted_txn(db, folio_a, TransactionType.PURCHASE, date(2024, 1, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"))
    _persisted_txn(db, folio_b, TransactionType.PURCHASE, date(2024, 1, 1), Decimal("3000.00"), Decimal("60.000"), Decimal("50.0000"))

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch((Decimal("50.0000"), date(2024, 1, 1))),
    ), patch(
        "app.services.dashboard.holdings.get_previous_nav_from_cache",
        return_value=None,
    ):
        rows = asyncio.run(compute_holdings(db, [member_a.id, member_b.id]))

    assert len(rows) == 2
    names = {row.household_member_name for row in rows}
    assert names == {"Mom", "Dad"}


def test_compute_holdings_processes_same_date_purchase_before_redemption():
    """A same-day purchase and redemption must process purchase-first
    regardless of insertion/id order, since a redemption can't legitimately
    consume units that arrive the same day but are inserted after it."""
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    folio = _folio(db, member, scheme)
    same_date = date(2024, 3, 1)
    # Insert the REDEMPTION row first (before the PURCHASE it depends on) —
    # this is deliberately the "bad" insertion order the old id-only sort
    # would sometimes produce, to prove the fix doesn't depend on luck.
    _persisted_txn(db, folio, TransactionType.REDEMPTION, same_date, Decimal("3000.00"), Decimal("50.000"), Decimal("60.0000"))
    _persisted_txn(db, folio, TransactionType.PURCHASE, same_date, Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"))

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch((Decimal("60.0000"), date(2024, 6, 1))),
    ), patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None):
        rows = asyncio.run(compute_holdings(db, [member.id]))

    assert len(rows) == 1
    # Purchase (100u) processed before redemption (50u) -> 50u remain, fully
    # from the purchase lot, cost basis 50*50=2500. If the redemption had
    # processed first (no lots yet), it would silently no-op, leaving
    # units_held=100 and cost_basis=5000 instead — this assertion would
    # catch that regression directly.
    assert rows[0].units_held == "50.000"
    assert Decimal(rows[0].amount_invested) == Decimal("2500.00")


def test_compute_holdings_reuses_same_day_cache_for_sorted_member_set():
    import asyncio

    db = _session()
    member_a = _household_member(db, name="Mom")
    member_b = _household_member(db, name="Dad")
    scheme = _scheme(db)
    folio = _folio(db, member_a, scheme)
    _persisted_txn(
        db, folio, TransactionType.PURCHASE, date(2024, 1, 1),
        Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"),
    )
    nav_lookup = _mock_nav_batch((Decimal("60.0000"), date.today()))

    with (
        patch("app.services.dashboard.holdings.get_navs_on_or_before", new=nav_lookup),
        patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None),
    ):
        first = asyncio.run(compute_holdings(db, [member_a.id, member_b.id]))
        second = asyncio.run(compute_holdings(db, [member_b.id, member_a.id]))

    assert second == first
    nav_lookup.assert_awaited_once()


def test_compute_holdings_caches_delayed_nav_for_holdings_and_allocation_calls():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    folio = _folio(db, member, scheme)
    _persisted_txn(
        db, folio, TransactionType.PURCHASE, date(2024, 1, 1),
        Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"),
    )
    yesterday = date.fromordinal(date.today().toordinal() - 1)
    nav_lookup = _mock_nav_batch((Decimal("60.0000"), yesterday))

    with (
        patch("app.services.dashboard.holdings.get_navs_on_or_before", new=nav_lookup),
        patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None),
    ):
        holdings_rows = asyncio.run(compute_holdings(db, [member.id]))
        allocation_rows = asyncio.run(compute_holdings(db, [member.id]))

    assert allocation_rows == holdings_rows
    assert holdings_rows[0].current_nav == "60.0000"
    nav_lookup.assert_awaited_once()


def test_compute_holdings_recomputes_expired_entry_through_generation_guard():
    import asyncio

    async def scenario():
        db = _session()
        member = _household_member(db)
        scheme = _scheme(db)
        folio = _folio(db, member, scheme)
        _persisted_txn(
            db, folio, TransactionType.PURCHASE, date(2024, 1, 1),
            Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"),
        )
        now = [1000.0]
        expired_compute_started = asyncio.Event()
        release_expired_compute = asyncio.Event()

        async def lookup(_db, scheme_date_pairs, *, allow_stale_today=False):
            call_number = nav_lookup.await_count
            if call_number == 2:
                expired_compute_started.set()
                await release_expired_compute.wait()
            nav = Decimal(str(59 + call_number))
            return {item.id: (nav, date.today()) for item, _ in scheme_date_pairs}

        with (
            patch("app.services.dashboard.holdings._holdings_cache_clock", side_effect=lambda: now[0]),
            patch("app.services.dashboard.holdings.get_navs_on_or_before", side_effect=lookup) as nav_lookup,
            patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None),
        ):
            first = await compute_holdings(db, [member.id])
            now[0] += 901.0
            expired_task = asyncio.create_task(compute_holdings(db, [member.id]))
            await asyncio.wait_for(expired_compute_started.wait(), timeout=1)
            invalidate_holdings_cache(member.id)
            release_expired_compute.set()
            expired = await expired_task
            fresh = await compute_holdings(db, [member.id])

        assert first[0].current_nav == "60"
        assert expired[0].current_nav == "61"
        assert fresh[0].current_nav == "62"
        assert nav_lookup.await_count == 3

    asyncio.run(scenario())


def test_compute_holdings_reuses_entry_inside_ttl_window():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    folio = _folio(db, member, scheme)
    _persisted_txn(
        db, folio, TransactionType.PURCHASE, date(2024, 1, 1),
        Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"),
    )
    now = [1000.0]
    nav_lookup = _mock_nav_batch((Decimal("60.0000"), date.today()))

    with (
        patch("app.services.dashboard.holdings._holdings_cache_clock", side_effect=lambda: now[0]),
        patch("app.services.dashboard.holdings.get_navs_on_or_before", new=nav_lookup),
        patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None),
    ):
        first = asyncio.run(compute_holdings(db, [member.id]))
        now[0] += 899.0
        second = asyncio.run(compute_holdings(db, [member.id]))

    assert second == first
    nav_lookup.assert_awaited_once()


def test_invalidation_cannot_interleave_between_generation_check_and_publish():
    import asyncio
    import app.services.dashboard.holdings as holdings_module

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    folio = _folio(db, member, scheme)
    _persisted_txn(
        db, folio, TransactionType.PURCHASE, date(2024, 1, 1),
        Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"),
    )
    publish_reached = threading.Event()
    invalidation_attempted = threading.Event()
    invalidation_completed = threading.Event()
    original_cache = holdings_module._holdings_cache

    class PausingCache(dict):
        def __setitem__(self, key, value):
            publish_reached.set()
            assert invalidation_attempted.wait(timeout=2)
            # On the broken implementation invalidation completes in this
            # exact gap. With the cache lock it must wait until publication.
            invalidation_completed.wait(timeout=0.2)
            super().__setitem__(key, value)

    holdings_module._holdings_cache = PausingCache(original_cache)

    def invalidate_during_publish():
        assert publish_reached.wait(timeout=2)
        invalidation_attempted.set()
        invalidate_holdings_cache(member.id)
        invalidation_completed.set()

    invalidator = threading.Thread(target=invalidate_during_publish)
    invalidator.start()
    try:
        with (
            patch(
                "app.services.dashboard.holdings.get_navs_on_or_before",
                new=_mock_nav_batch((Decimal("60.0000"), date.today())),
            ),
            patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None),
        ):
            asyncio.run(compute_holdings(db, [member.id]))
        invalidator.join(timeout=2)
        assert not invalidator.is_alive()
        cache_key = ((member.id,), date.today(), None, False)
        assert cache_key not in holdings_module._holdings_cache
    finally:
        holdings_module._holdings_cache = original_cache


def test_late_compute_cannot_publish_after_import_invalidation():
    import asyncio

    async def scenario():
        db = _session()
        member = _household_member(db)
        scheme = _scheme(db)
        folio = _folio(db, member, scheme)
        _persisted_txn(
            db, folio, TransactionType.PURCHASE, date(2024, 1, 1),
            Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"),
        )
        stale_compute_started = asyncio.Event()
        release_stale_compute = asyncio.Event()

        async def lookup(_db, scheme_date_pairs, *, allow_stale_today=False):
            if not stale_compute_started.is_set():
                stale_compute_started.set()
                await release_stale_compute.wait()
                nav = Decimal("60.0000")
            else:
                nav = Decimal("61.0000")
            return {item.id: (nav, date.today()) for item, _ in scheme_date_pairs}

        with (
            patch("app.services.dashboard.holdings.get_navs_on_or_before", side_effect=lookup) as nav_lookup,
            patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None),
        ):
            stale_task = asyncio.create_task(compute_holdings(db, [member.id]))
            await stale_compute_started.wait()
            invalidate_holdings_cache(member.id)
            release_stale_compute.set()
            stale = await stale_task
            fresh = await compute_holdings(db, [member.id])

        assert stale[0].current_nav == "60.0000"
        assert fresh[0].current_nav == "61.0000"
        assert nav_lookup.await_count == 2

    asyncio.run(scenario())


def test_compute_holdings_combines_opening_facts_across_folios():
    import asyncio
    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    for number, on_date, units, source in [
        ("one", date(2018, 1, 1), "100", CostSource.CAS_COST),
        ("two", date(2016, 1, 1), "200", CostSource.NAV_ON_START),
    ]:
        folio = _folio(db, member, scheme, folio_number=number)
        row = _persisted_txn(db, folio, TransactionType.OPENING_BALANCE, on_date,
                             Decimal(units) * 10, Decimal(units), Decimal("10"))
        row.origin, row.cost_source = TransactionOrigin.CAS_OPENING, source
        db.commit()
    with patch("app.services.dashboard.holdings.get_navs_on_or_before", new=_mock_nav_batch((Decimal("60"), date.today()))), \
         patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None):
        [row] = asyncio.run(compute_holdings(db, [member.id]))
    assert row.units_held == "300.000"
    assert row.opening_lot.model_dump() == {"units": "300.000", "since": date(2016, 1, 1), "cost_source": "nav_on_start"}


# ---- Phase 3 (#3): new row types in FIFO ----


def test_reversal_cancels_its_purchase():
    txns = [
        _txn(TransactionType.PURCHASE_SIP, date(2020, 1, 7), Decimal("5000.00"), Decimal("43.210"), Decimal("115.7100")),
        _txn(TransactionType.PURCHASE_SIP, date(2020, 2, 7), Decimal("5000.00"), Decimal("40.000"), Decimal("125.0000")),
        _txn(TransactionType.REVERSAL, date(2020, 2, 10), Decimal("5000.00"), Decimal("40.000"), Decimal("125.0000")),
    ]
    units, cost, realized = _process_folio_lots(txns)
    # cost = units × NAV (corrected 2026-10-06)
    assert units == Decimal("43.210") and cost == Decimal("4999.8291") and realized == 0


def test_reversal_without_matching_lot_consumes_newest_without_gain():
    txns = [
        _txn(TransactionType.PURCHASE, date(2020, 1, 1), Decimal("1000.00"), Decimal("10.000"), Decimal("100.0000")),
        _txn(TransactionType.PURCHASE, date(2020, 2, 1), Decimal("2200.00"), Decimal("20.000"), Decimal("110.0000")),
        _txn(TransactionType.REVERSAL, date(2020, 3, 1), Decimal("550.00"), Decimal("5.000"), Decimal("110.0000")),
    ]
    units, cost, realized = _process_folio_lots(txns)
    assert units == Decimal("25.000") and realized == 0
    assert cost == Decimal("10.000") * 100 + Decimal("15.000") * 110


def test_bonus_lot_has_zero_cost():
    txns = [
        _txn(TransactionType.PURCHASE, date(2015, 1, 1), Decimal("1000.00"), Decimal("100.000"), Decimal("10.0000")),
        _txn(TransactionType.BONUS, date(2016, 1, 1), Decimal("0"), Decimal("100.000"), Decimal("0")),
        _txn(TransactionType.REDEMPTION, date(2020, 1, 1), Decimal("6000.00"), Decimal("150.000"), Decimal("40.0000")),
    ]
    units, cost, realized = _process_folio_lots(txns)
    assert units == Decimal("50.000") and cost == Decimal("0")
    assert realized == Decimal("100.000") * 30 + Decimal("50.000") * 40


def test_gift_in_adds_lot_and_gift_out_has_no_realised_gain():
    txns = [
        _txn(TransactionType.GIFT_IN, date(2015, 1, 1), Decimal("1000.00"), Decimal("100.000"), Decimal("10.0000")),
        _txn(TransactionType.GIFT_OUT, date(2020, 1, 1), Decimal("1600.00"), Decimal("40.000"), Decimal("40.0000")),
    ]
    units, cost, realized = _process_folio_lots(txns)
    assert units == Decimal("60.000") and cost == Decimal("600.000") and realized == 0


def test_segregation_units_are_counted():
    txns = [_txn(TransactionType.SEGREGATION, date(2020, 1, 24), Decimal("0"), Decimal("1200.000"), Decimal("0"))]
    units, cost, realized = _process_folio_lots(txns)
    assert units == Decimal("1200.000") and cost == 0


def test_compute_holdings_processes_same_date_reversal_after_its_purchase():
    """Phase 3 review: a same-day REVERSAL must sort after the purchase it
    cancels, whatever the insertion order (it's in _LOT_CONSUMING_TYPES)."""
    import asyncio

    db = _session()
    member = _household_member(db)
    folio = _folio(db, member, _scheme(db))
    same_date = date(2024, 3, 5)
    _persisted_txn(db, folio, TransactionType.PURCHASE, date(2024, 1, 5), Decimal("1000.00"), Decimal("10.000"), Decimal("100.0000"))
    _persisted_txn(db, folio, TransactionType.REVERSAL, same_date, Decimal("5000.00"), Decimal("40.000"), Decimal("125.0000"))
    _persisted_txn(db, folio, TransactionType.PURCHASE_SIP, same_date, Decimal("5000.00"), Decimal("40.000"), Decimal("125.0000"))

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch((Decimal("130.0000"), date(2024, 6, 1))),
    ), patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None):
        rows = asyncio.run(compute_holdings(db, [member.id]))

    assert rows[0].units_held == "10.000"
    assert Decimal(rows[0].amount_invested) == Decimal("1000.00")



def test_holdings_plan_verified_requires_every_folio():
    import asyncio
    db = _session()
    member, scheme = _household_member(db), _scheme(db)
    first, second = _folio(db, member, scheme), _folio(db, member, scheme, folio_number="456/78")
    first.plan_verified, second.plan_verified = True, False
    for folio in (first, second):
        _persisted_txn(db, folio, TransactionType.PURCHASE, date(2024, 1, 1), Decimal("100"), Decimal("10"), Decimal("10"))
    db.commit()
    with patch("app.services.dashboard.holdings.get_navs_on_or_before", new=_mock_nav_batch(None)):
        [holding] = asyncio.run(compute_holdings(db, [member.id]))
    assert holding.plan_verified is False


def test_fifo_state_incremental_matches_batch():
    from app.services.dashboard.holdings import FifoState
    txns = [
        _txn(TransactionType.PURCHASE, date(2024, 1, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000")),
        _txn(TransactionType.REDEMPTION, date(2024, 6, 1), Decimal("3000.00"), Decimal("50.000"), Decimal("60.0000")),
    ]
    state = FifoState()
    state.apply(txns[0])
    assert (state.units, state.cost) == (Decimal("100.000"), Decimal("5000.00"))
    state.apply(txns[1])
    assert (state.units, state.cost, state.realized_gain) == _process_folio_lots(txns)


def test_realized_summary_includes_zero_unit_folios():
    from app.services.dashboard.holdings import compute_realized_summary
    db = _session()
    member = _household_member(db)
    sold = _scheme(db, "Franklin Low Duration", amfi_code="1001")
    held = _scheme(db, "PPFAS Flexi Cap", amfi_code="1002")
    f1, f2 = _folio(db, member, sold), _folio(db, member, held, folio_number="9/9")
    for folio, kind, amount, units, nav in [
        (f1, TransactionType.PURCHASE, "1000", "100", "10"),
        (f1, TransactionType.REDEMPTION, "800", "100", "8"),
        (f2, TransactionType.PURCHASE, "1000", "100", "10"),
        (f2, TransactionType.REDEMPTION, "750", "50", "15"),
    ]:
        _persisted_txn(db, folio, kind, date(2019 if kind == TransactionType.PURCHASE else 2021, 1, 1),
                       Decimal(amount), Decimal(units), Decimal(nav))
    summary = compute_realized_summary(db, [member.id])
    by_name = {f.scheme_name: f for f in summary.funds}
    assert Decimal(by_name["Franklin Low Duration"].realized_gain) == Decimal("-200")
    assert by_name["Franklin Low Duration"].fully_sold
    assert Decimal(by_name["PPFAS Flexi Cap"].realized_gain) == Decimal("250")
    assert not by_name["PPFAS Flexi Cap"].fully_sold
    assert Decimal(summary.total) == Decimal("50")



def test_nav_six_days_old_is_stale():
    import asyncio
    from datetime import timedelta
    db = _session()
    member = _household_member(db)
    folio = _folio(db, member, _scheme(db))
    _persisted_txn(db, folio, TransactionType.PURCHASE, date(2024,1,1), Decimal("100"), Decimal("10"), Decimal("10"))
    with patch("app.services.dashboard.holdings.get_navs_on_or_before", _mock_nav_batch((Decimal("20"), date.today()-timedelta(days=6)))):
        [row] = asyncio.run(compute_holdings(db,[member.id]))
    assert row.stale_nav is True


def test_realized_summary_uses_amount_half_up_rounding():
    from app.services.dashboard.holdings import compute_realized_summary
    db = _session()
    member = _household_member(db)
    folio = _folio(db,member,_scheme(db))
    _persisted_txn(db,folio,TransactionType.PURCHASE,date(2024,1,1),Decimal("1"),Decimal("1"),Decimal("1"))
    _persisted_txn(db,folio,TransactionType.REDEMPTION,date(2024,2,1),Decimal("1.01"),Decimal("1"),Decimal("1.0050"))
    summary = compute_realized_summary(db,[member.id])
    assert summary.total == summary.funds[0].realized_gain == "0.01"


def test_purchase_cost_includes_stamp_duty_and_sale_carries_its_share():
    buy = _txn(TransactionType.PURCHASE_SIP, date(2025, 10, 6), Decimal("4999.75"), Decimal("100.000"), Decimal("49.9975"))
    buy.stamp_duty = Decimal("0.25")
    sell = _txn(TransactionType.REDEMPTION, date(2026, 1, 6), Decimal("2750.00"), Decimal("50.000"), Decimal("55.0000"))
    units, cost, realized = _process_folio_lots([buy, sell])
    assert units == Decimal("50.000")
    assert cost == Decimal("2500.00")          # half of 5,000.00, not of 4,999.75
    assert realized == Decimal("250.00")       # 50 × (55 − 50.00)


def test_purchase_without_stamp_duty_keeps_units_times_nav():
    buy = _txn(TransactionType.PURCHASE, date(2019, 1, 1), Decimal("5000.00"), Decimal("100.000"), Decimal("50.0000"))
    assert _process_folio_lots([buy])[1] == Decimal("5000.00")


def test_average_cost_with_stamp_duty_has_no_exponent():
    """(4,999.75 + 0.25) / 100 divides exactly, and Decimal then keeps the
    exponent form 5E+1, which the frontend shows as 0.00 (review 8 Oct)."""
    buy = _txn(TransactionType.PURCHASE_SIP, date(2025, 10, 6), Decimal("4999.75"), Decimal("100.000"), Decimal("49.9975"))
    buy.stamp_duty = Decimal("0.25")
    units, cost, _ = _process_folio_lots([buy])
    assert "E" not in str(cost / units)
    assert cost / units == Decimal("50")


def test_holding_row_sebi_category_defaults_to_none_when_not_supplied():
    from app.services.dashboard.schemas import HoldingRow

    assert HoldingRow.model_fields["sebi_category"].default is None


def _classified_holding(db, category, name, *, priced=True):
    import asyncio

    class FixedDate(date):
        @classmethod
        def today(cls):
            return cls(2026, 9, 30)

    member = _household_member(db)
    scheme = _scheme(db, name)
    scheme.sebi_category = category
    folio = _folio(db, member, scheme)
    imported = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED,
                      uploaded_at=datetime(2026, 9, 30, tzinfo=timezone.utc))
    db.add(imported)
    db.flush()
    db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=TransactionType.PURCHASE,
                       date=date(2024, 1, 1), amount=Decimal("100"), units=Decimal("10"), nav=Decimal("10")))
    db.commit()
    price = (Decimal("20"), date(2026, 9, 30)) if priced else None
    with patch("app.services.dashboard.holdings.date", FixedDate), patch(
        "app.services.dashboard.holdings.get_navs_on_or_before", new=_mock_nav_batch(price)
    ):
        [row] = asyncio.run(compute_holdings(db, [member.id]))
    return row


def test_row_carries_debt_type_and_source(db_session):
    for priced in (True, False):
        row = _classified_holding(db_session, "Debt Scheme - Liquid Fund", "Beacon Liquid Fund", priced=priced)
        assert (row.asset_class, row.debt_type, row.class_source, row.low_confidence) == (
            "Debt", "overnight_liquid", "category", False)
        [parent] = _consolidate([row])
        assert parent.debt_type == parent.children[0].debt_type == row.debt_type
        assert parent.class_source == parent.children[0].class_source == row.class_source


def test_old_row_fields_unchanged(db_session):
    row = _classified_holding(db_session, "Debt Scheme - Liquid Fund", "Beacon Liquid Fund")
    assert tuple(Decimal(getattr(row, field)) for field in (
        "units_held", "amount_invested", "current_value", "realized_gain"
    )) == (Decimal("10"), Decimal("100"), Decimal("200"), Decimal("0"))
    assert row.scheme_name == "Beacon Liquid Fund"
    assert row.sebi_category == "Debt Scheme - Liquid Fund"
    assert row.current_nav_date == date(2026, 9, 30)


def test_low_confidence_flag_for_name_decided_class(db_session):
    row = _classified_holding(db_session, "Unclassified", "Beacon Liquid Fund")
    assert row.class_source == "name" and row.low_confidence is True
    [parent] = _consolidate([row])
    assert parent.low_confidence is parent.children[0].low_confidence is True


# Run 4: round child money once to paisa, then sum those displayed children.
def _consolidation_rows():
    from app.services.dashboard.schemas import HoldingRow
    sid, a, b = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    base = dict(scheme_id=str(sid), scheme_name="Shared Direct Fund", amc_name="Synthetic AMC", asset_class="Equity",
        plan_type=PlanType.DIRECT, current_nav="20", current_nav_date=date(2026, 10, 30), today_gain="0", realized_gain="0")
    return [HoldingRow(**base, household_member_id=str(a), household_member_name="Asha", units_held="10",
        amount_invested="100.015", average_nav="10.0015", current_value="200.005", unrealized_gain="99.99", current_profit_total="99.99"),
      HoldingRow(**base, household_member_id=str(b), household_member_name="Dev", units_held="30",
        amount_invested="450.024", average_nav="15.0008", current_value="600.015", unrealized_gain="149.991", current_profit_total="149.991")]


def _consolidate(rows, rates=None):
    from app.services.dashboard.holdings import consolidate_holdings
    return consolidate_holdings(rows, rates or {})


def test_two_members_one_fund_parent_equals_sum_of_children_to_the_paisa():
    [parent] = _consolidate(_consolidation_rows())
    assert parent.units_held == "40"
    for field in ("amount_invested", "current_value", "realized_gain", "unrealized_gain"):
        assert Decimal(getattr(parent, field)) == sum((Decimal(getattr(c, field)) for c in parent.children), Decimal("0"))
    assert parent.amount_invested == "550.04"  # 100.02 + 450.02.
    assert parent.current_value == "800.03"  # 200.01 + 600.02.


def test_average_price_is_total_cost_over_total_units_not_the_mean_of_child_prices():
    [parent] = _consolidate(_consolidation_rows())
    assert Decimal(parent.average_price) == Decimal("550.04") / Decimal("40")
    assert Decimal(parent.average_price) != (Decimal("10.0015") + Decimal("15.0008")) / 2


def test_parent_xirr_equals_stored_combined_scope_rate_and_child_equals_member_rate():
    rows = _consolidation_rows(); sid = uuid.UUID(rows[0].scheme_id)
    [parent] = _consolidate(rows, {"combined": {sid: "0.1234"}, rows[0].household_member_id: {sid: "0.1111"}})
    assert parent.xirr == "0.1234"
    assert [c.xirr for c in parent.children] == ["0.1111", None]


def test_child_units_prices_and_folio_units_are_plain_text_never_exponent_form():
    """A hand-built row can carry "5E+1" (review 2 Nov); the browser parses these strings, so every one is made plain."""
    from app.services.dashboard.schemas import FolioSlice
    rows = _consolidation_rows()
    rows[0].units_held, rows[0].current_nav = "1E+1", "2E+1"
    rows[0].folios = [FolioSlice(folio_id="f1", folio_masked="XXXX1234", folio_number="1234",
                               units="1E+1", invested="100.02", value="200.01")]
    [parent] = _consolidate(rows)
    assert parent.children[0].units_held == "10" and parent.children[0].current_nav == "20"
    assert parent.children[0].folios[0].units == "10"
    assert parent.current_nav == "20"  # "2E+1" and "20" are the same price, so the parent still shows it


def test_direct_and_regular_stay_separate_parents():
    rows = _consolidation_rows(); rows[1].plan_type = PlanType.REGULAR
    assert len(_consolidate(rows)) == 2


def test_fund_held_by_one_member_is_a_parent_with_one_child():
    [parent] = _consolidate(_consolidation_rows()[:1])
    assert len(parent.children) == 1
    assert parent.amount_invested == parent.children[0].amount_invested


def _holding_with_folio_number(folio_number):
    import asyncio

    db = _session()
    member = _household_member(db)
    folio = _folio(db, member, _scheme(db), folio_number=folio_number)
    _persisted_txn(db, folio, TransactionType.PURCHASE, date(2024, 1, 1), Decimal("100"), Decimal("10"), Decimal("10"))
    with patch("app.services.dashboard.holdings.get_navs_on_or_before", new=_mock_nav_batch((Decimal("20"), date.today()))):
        [row] = asyncio.run(compute_holdings(db, [member.id]))
    return row, str(folio.id)


def test_long_numeric_folio_keeps_legacy_mask_and_amounts():
    row, _ = _holding_with_folio_number("123456789012")
    assert row.folios[0].folio_masked == "XXXX9012"
    assert Decimal(row.folios[0].units) == Decimal("10")
    assert Decimal(row.folios[0].invested) == Decimal("100")
    assert Decimal(row.folios[0].value) == Decimal("200")


def test_family_row_has_full_folio_number_and_old_masked_field():
    row, folio_id = _holding_with_folio_number("10234567 / 0")
    [slice_] = row.model_dump(mode="json")["folios"]
    assert slice_["folio_masked"] == "XXXX / 0"
    assert slice_["folio_number"] == "10234567 / 0"
    assert set(slice_) == {"folio_id", "folio_masked", "units", "invested", "value", "folio_number"}
    assert slice_["folio_id"] == folio_id
    assert Decimal(slice_["units"]) == Decimal("10")
    assert Decimal(slice_["invested"]) == Decimal("100")
    assert Decimal(slice_["value"]) == Decimal("200")

    [parent] = _consolidate([row])
    [combined_slice] = parent.model_dump(mode="json")["children"][0]["folios"]
    assert combined_slice["folio_number"] == slice_["folio_number"]
    assert combined_slice["folio_masked"] == slice_["folio_masked"]


def test_short_folio_and_slash_folio():
    for number, masked in (("123", "XXXX123"), ("123/45", "XXXX3/45")):
        row, _ = _holding_with_folio_number(number)
        [folio] = row.folios
        assert folio.folio_masked == masked
        assert folio.folio_number == number


def test_folio_with_letters_is_returned_whole():
    row, _ = _holding_with_folio_number("AB123cdE")
    [folio] = row.folios
    assert folio.folio_masked == "XXXX3cdE"
    assert folio.folio_number == "AB123cdE"


def test_stale_and_nav_unavailable_flags_carry_to_parent_and_child():
    rows = _consolidation_rows(); rows[0].stale_nav = True
    rows[1].nav_unavailable = True; rows[1].current_value = None; rows[1].unrealized_gain = None
    [parent] = _consolidate(rows)
    assert parent.stale_nav and parent.nav_unavailable
    assert parent.children[0].stale_nav and parent.children[1].nav_unavailable
    assert parent.current_value is None and parent.unrealized_gain is None


def test_household_with_more_than_four_members_shows_dash_for_member_xirr():
    rows = _consolidation_rows(); sid = uuid.UUID(rows[0].scheme_id)
    rates = {"combined": {sid: "0.2"}, **{r.household_member_id: {sid: "0.1"} for r in rows}}
    rates.update({str(uuid.uuid4()): {} for _ in range(3)})
    [parent] = _consolidate(rows, rates)
    assert parent.xirr == "0.2"
    assert all(c.xirr is None for c in parent.children)


def test_opening_balance_disclaimer_is_inherited_by_the_parent():
    from app.services.dashboard.schemas import OpeningLotInfo
    rows = _consolidation_rows()
    rows[0].opening_lot = OpeningLotInfo(units="5", since=date(2020, 1, 1), cost_source="cas_cost")
    rows[1].opening_lot = OpeningLotInfo(units="10", since=date(2019, 1, 1), cost_source="nav_on_start")
    [parent] = _consolidate(rows)
    assert parent.opening_lot.units == "15"
    assert parent.opening_lot.since == date(2019, 1, 1)
    assert parent.opening_lot.cost_source == "nav_on_start"
    assert parent.children[0].opening_lot.cost_source == "cas_cost"


def test_folio_paisa_allocation_never_makes_a_small_positive_folio_negative():
    import asyncio
    db = _session(); member = _household_member(db); scheme = _scheme(db)
    for index in range(4):
        folio = _folio(db, member, scheme, folio_number=f"12345678{index}")
        _persisted_txn(db, folio, TransactionType.PURCHASE, date(2024, 1, 1), Decimal("0.01"), Decimal("0.001"), Decimal("5"))
    with patch("app.services.dashboard.holdings.get_navs_on_or_before", new=_mock_nav_batch((Decimal("5"), date.today()))):
        [row] = asyncio.run(compute_holdings(db, [member.id]))
    for field in ("invested", "value"):
        values = [Decimal(getattr(f, field)) for f in row.folios]
        assert min(values) >= 0
        assert sum(values, Decimal("0")) == Decimal("0.02")


def test_average_price_is_plain_decimal_text_never_exponent_form():
    # 5000 / 100 divides exactly and Decimal keeps "5E+1"; the screen read that as 0.00 (review 1 Nov).
    row = _consolidation_rows()[0].model_copy(update={"units_held": "100.000", "amount_invested": "5000.00000"})
    [parent] = _consolidate([row])
    assert parent.average_price == "50"
    assert parent.children[0].average_nav == "50"


def test_holdings_day_is_the_india_date_when_utc_is_still_yesterday(monkeypatch):
    """19:00 UTC on 4 Mar is 00:30 IST on 5 Mar: the holdings cache day must be the Indian day, not the host's."""
    from app.services.dashboard import held_nav_refresh

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2031, 3, 4, 19, 0, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(held_nav_refresh, "datetime", FrozenDatetime)
    member_id = uuid.uuid4()
    key = ((member_id,), date(2031, 3, 5), None, False)
    with _holdings_cache_lock:
        _holdings_cache[key] = _HoldingsCacheEntry(rows=["sentinel"], cached_at=time.monotonic())
    try:
        assert peek_cached_holdings([member_id]) == ["sentinel"]
    finally:
        invalidate_holdings_cache(member_id)


def test_coarse_cas_heading_with_no_name_hint_keeps_its_legacy_bucket():
    import asyncio

    db = _session()
    member = _household_member(db)
    scheme = _scheme(db)
    scheme.source = SchemeSource.CAS_ONLY
    scheme.sebi_category = "EQUITY"
    scheme.name = "XYZ Bluechip Fund - Direct Growth"
    db.commit()
    folio = _folio(db, member, scheme)
    _persisted_txn(db, folio, TransactionType.PURCHASE, date(2024, 1, 1), Decimal("100"), Decimal("10"), Decimal("10"))

    with patch(
        "app.services.dashboard.holdings.get_navs_on_or_before",
        new=_mock_nav_batch((Decimal("12"), date.today())),
    ), patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None):
        [row] = asyncio.run(compute_holdings(db, [member.id]))

    assert row.asset_class == "Equity"


def test_cache_is_dropped_when_another_worker_changes_the_transactions(db_session):
    # 21 Dec QA (-17.9% lifetime return): staging runs 3 workers, each with its own holdings cache. An import
    # handled by another worker never calls invalidate_holdings_cache here, so this worker kept old rows for 15 min.
    import asyncio

    member, schemes = _stored_holdings(db_session)
    with patch("app.services.dashboard.nav._fetch_nav_history", new=AsyncMock(side_effect=AssertionError("unexpected fetch"))):
        before = asyncio.run(compute_holdings(db_session, [member.id]))
        assert peek_cached_holdings([member.id], db_session) == before
        folio = db_session.query(Folio).filter(Folio.scheme_id == schemes[0].id).one()
        db_session.add(Transaction(folio_id=folio.id, import_id=db_session.query(Import).one().id,
                                   type=TransactionType.PURCHASE, date=date(2024, 2, 1),
                                   amount=Decimal("5000"), units=Decimal("100"), nav=Decimal("50")))
        db_session.commit()
        assert peek_cached_holdings([member.id], db_session) is None  # the old entry is no longer trusted
        after = asyncio.run(compute_holdings(db_session, [member.id]))
    units = {row.scheme_id: Decimal(row.units_held) for row in after}
    assert units[str(schemes[0].id)] == Decimal("200")
    assert {row.scheme_id: Decimal(row.units_held) for row in before}[str(schemes[0].id)] == Decimal("100")
