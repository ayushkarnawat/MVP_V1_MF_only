import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from app.models.enums import ImportStatus, PlanType, TransactionType as T
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.dashboard import holdings
from app.services.explore.held import held_by, held_scheme_ids


ON = date(2026, 11, 1)
NOW = datetime(2026, 11, 1, tzinfo=timezone.utc)


@pytest.fixture
def households(db_session, monkeypatch):
    monkeypatch.setattr(holdings, "today_ist", lambda: ON)
    schemes = [Scheme(id=uuid4(), name=f"Synthetic Fund {i}", amc_name="Example AMC",
                      sebi_category="Equity Scheme - Flexi Cap Fund") for i in range(2)]
    db_session.add_all(schemes)
    db_session.flush()
    # Each row is one household; the final household has folios but no rows.
    cases = [
        [(T.PURCHASE, "10")],
        [(T.PURCHASE, "10"), (T.REDEMPTION, "10")],
        [(T.PURCHASE, "10"), (T.SWITCH_OUT, "10")],
        [(T.SWITCH_IN, "10"), (T.REDEMPTION, "4")],
        [(T.OPENING_BALANCE, "10"), (T.GIFT_OUT, "3")],
        [(T.PURCHASE_SIP, "10"), (T.REVERSAL, "10")],
        [(T.GIFT_IN, "2"), (T.BONUS, "1"), (T.DIVIDEND_REINVEST, "1")],
        [(T.SEGREGATION, "1"), (T.DIVIDEND_PAYOUT, "9"), (T.MISC, "9")],
        [(T.REDEMPTION, "20"), (T.PURCHASE, "1")],
        [],
    ]
    result = []
    for i, rows in enumerate(cases):
        user = User(id=uuid4(), phone_number=f"synthetic-held-{i}", created_at=NOW)
        db_session.add(user)
        db_session.flush()
        members = [HouseholdMember(id=uuid4(), user_id=user.id, name=f"Asha Example {i}", created_at=NOW),
                   HouseholdMember(id=uuid4(), user_id=user.id, name=f"Bela Example {i}", created_at=NOW)]
        db_session.add_all(members)
        db_session.flush()
        imp = Import(id=uuid4(), household_member_id=members[0].id,
                     status=ImportStatus.CONFIRMED, uploaded_at=NOW)
        db_session.add(imp)
        db_session.flush()
        folios = [Folio(id=uuid4(), household_member_id=members[j % 2].id,
                        scheme_id=schemes[j // 2].id, folio_number=f"SYN-{i}-{j}",
                        plan_type=PlanType.DIRECT) for j in range(4)]
        # An extra folio tests multiple folios for the same member and scheme.
        folios.append(Folio(id=uuid4(), household_member_id=members[0].id,
                            scheme_id=schemes[0].id, folio_number=f"SYN-{i}-extra",
                            plan_type=PlanType.REGULAR))
        db_session.add_all(folios)
        db_session.flush()
        for n, (kind, units) in enumerate(rows):
            db_session.add(Transaction(id=uuid4(), folio_id=folios[0].id, import_id=imp.id,
                                       type=kind, date=date(2026, 10, n + 1),
                                       units=Decimal(units), amount=Decimal(units) * Decimal("10"),
                                       nav=Decimal("10")))
        if i == 0:
            for folio in (folios[1], folios[4]):
                db_session.add(Transaction(id=uuid4(), folio_id=folio.id, import_id=imp.id,
                                           type=T.PURCHASE, date=ON, units=Decimal("0.001"),
                                           amount=Decimal("0.01"), nav=Decimal("10")))
        result.append((user, members))
    db_session.flush()
    yield result, schemes
    for _, members in result:
        for member in members:
            holdings.invalidate_holdings_cache(member.id)


def _compute_held_ids(db, members) -> frozenset[UUID]:
    # Stored prices only: this oracle must never fetch or write NAV data.
    rows = asyncio.run(holdings.compute_holdings(db, [m.id for m in members], stored_only=True))
    return frozenset(UUID(row.scheme_id) for row in rows if Decimal(row.units_held) > 0)


def test_held_equals_compute_holdings_on_ten_synthetic_households(db_session, households):
    families, _ = households
    for user, members in families:
        sql_ids = held_scheme_ids(db_session, user.id)
        oracle_ids = _compute_held_ids(db_session, members)
        assert sql_ids == oracle_ids


def test_fully_redeemed_fund_is_not_held(db_session, households):
    families, schemes = households
    for i in (1, 2, 5):
        assert schemes[0].id not in held_scheme_ids(db_session, families[i][0].id)


def test_held_by_lists_members(db_session, households):
    families, schemes = households
    user, members = families[0]
    assert held_by(db_session, user.id, [s.id for s in schemes]) == {
        schemes[0].id: [m.name for m in members],
    }
    assert held_by(db_session, user.id, []) == {}
    assert held_by(db_session, families[9][0].id, [schemes[0].id]) == {}
    assert held_by(db_session, user.id, [schemes[1].id]) == {}


def test_household_with_no_transactions_is_empty(db_session, households):
    families, _ = households
    assert held_scheme_ids(db_session, families[9][0].id) == frozenset()
    assert held_scheme_ids(db_session, uuid4()) == frozenset()


def test_held_netting_uses_shared_lot_types_and_clamps_each_folio(db_session, households):
    families, schemes = households
    for i in (0, 3, 4, 6, 7, 8):
        assert held_scheme_ids(db_session, families[i][0].id) == frozenset({schemes[0].id})
