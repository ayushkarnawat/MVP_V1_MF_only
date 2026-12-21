import asyncio
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models.enums import ImportStatus, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.journal.links import (
    backlinks, capture_fund_block, context_facts, fund_block_today, fund_move_since, fund_notes,
)
from app.services.journal.notes import NoteLinkIn, NoteNotFound, create_note, soft_delete

NOW = datetime(2026, 12, 2, 6, tzinfo=timezone.utc)
SINCE, TODAY = date(2025, 12, 2), NOW.date()


@pytest.fixture
def portfolio(db_session):
    user = User(phone_number="+919000009108", created_at=NOW)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name="Rahul", created_at=NOW)
    scheme = Scheme(name="Alpha Flexi Cap", amc_name="Alpha", sebi_category="Flexi Cap")
    db_session.add_all([member, scheme])
    db_session.flush()
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number="invented-journal-8")
    record = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=NOW, confirmed_at=NOW)
    db_session.add_all([folio, record])
    db_session.flush()
    db_session.add(Transaction(folio_id=folio.id, import_id=record.id, date=SINCE,
        type=TransactionType.PURCHASE, amount=Decimal("1024.80"), units=Decimal("2"), nav=Decimal("512.40")))
    db_session.add_all([NavHistory(scheme_id=scheme.id, date=SINCE, nav=Decimal("512.40")),
        NavHistory(scheme_id=scheme.id, date=TODAY, nav=Decimal("610.27")),
        NavHistory(scheme_id=scheme.id, date=date(2026, 12, 3), nav=Decimal("999"))])
    db_session.flush()
    return SimpleNamespace(user_id=user.id, member_id=member.id, scheme_id=scheme.id)


def linked_note(db, portfolio, title="Alpha", **changes):
    params = dict(user_id=portfolio.user_id, member_id=portfolio.member_id, title=title, type_key="fund_note",
        body_doc={"type": "doc", "content": [{"type": "paragraph"}]},
        links=[NoteLinkIn("scheme", str(portfolio.scheme_id))], now=NOW)
    params.update(changes)
    return create_note(db, **params)


def test_snapshot_vs_today(db_session, portfolio):
    block = capture_fund_block(db_session, user_id=portfolio.user_id, scheme_id=portfolio.scheme_id, on=SINCE)
    assert block["scheme_id"] == str(portfolio.scheme_id) and block["captured_on"] == "2025-12-02"
    for key, value in {"nav": "512.40", "units": "2", "value": "1024.80"}.items():
        assert isinstance(block[key], str) and Decimal(block[key]) == Decimal(value)
    current = fund_block_today(db_session, user_id=portfolio.user_id, block=block, on=TODAY)
    assert current["nav"] == "610.2700" and current["nav_change_pct"] == "19.1"
    assert Decimal(current["value"]) == Decimal("1220.54")
    assert block["nav"] == "512.4000"
    move = fund_move_since(db_session, portfolio.scheme_id, SINCE, TODAY)
    assert move.nav_change_pct == "19.1" and move.category_change_pct is None


def test_other_account_404(db_session, portfolio):
    with pytest.raises(NoteNotFound):
        capture_fund_block(db_session, user_id=uuid.uuid4(), scheme_id=portfolio.scheme_id, on=TODAY)
    with pytest.raises(NoteNotFound):
        backlinks(db_session, user_id=uuid.uuid4(), kind="member", target_id=str(portfolio.member_id), today=TODAY)


def test_backlinks_by_fund(db_session, portfolio):
    saved = linked_note(db_session, portfolio)
    trashed = linked_note(db_session, portfolio, "Trashed")
    soft_delete(db_session, user_id=portfolio.user_id, note_id=trashed.id)
    assert [n.id for n in backlinks(db_session, user_id=portfolio.user_id, kind="scheme",
        target_id=str(portfolio.scheme_id), today=TODAY)] == [saved.id]
    assert [n.id for n in fund_notes(db_session, user_id=portfolio.user_id, scheme_id=portfolio.scheme_id, today=TODAY)] == [saved.id]
    assert fund_notes(db_session, user_id=uuid.uuid4(), scheme_id=portfolio.scheme_id, today=TODAY) == []


def test_context_facts_are_bounded_and_decimal_strings(db_session, portfolio):
    for i in range(7):
        linked_note(db_session, portfolio, str(i))
    result = asyncio.run(context_facts(db_session, user_id=portfolio.user_id, scheme_id=portfolio.scheme_id, now=NOW))
    assert Decimal(result["units"]) == Decimal("2") and Decimal(result["value"]) == Decimal("1220.54")
    assert result["xirr"] == "19.1"
    assert len(result["notes"]) == 5 and len(result["xray_rows"]) <= 3


def test_missing_nav_does_not_invent_change(db_session, portfolio):
    move = fund_move_since(db_session, portfolio.scheme_id, date(2020, 1, 1), TODAY)
    assert move.nav_change_pct is None and move.category_change_pct is None


def test_same_day_purchase_is_processed_before_redemption(db_session, portfolio):
    from sqlalchemy import select
    purchase = db_session.scalar(select(Transaction))
    purchase.id = uuid.UUID(int=999)
    db_session.add(Transaction(id=uuid.UUID(int=1), folio_id=purchase.folio_id, import_id=purchase.import_id,
        date=SINCE, type=TransactionType.REDEMPTION, amount=Decimal("512.40"), units=Decimal("1"), nav=Decimal("512.40")))
    db_session.flush()
    block = capture_fund_block(db_session, user_id=portfolio.user_id, scheme_id=portfolio.scheme_id, on=TODAY)
    assert Decimal(block["units"]) == Decimal("1") and Decimal(block["value"]) == Decimal("610.27")


@pytest.mark.parametrize("block", [{}, {"scheme_id": str(uuid.UUID(int=101)), "nav": "NaN"},
                                        {"scheme_id": str(uuid.UUID(int=101)), "nav": "abc"}])
def test_malformed_fund_block_rejected(db_session, portfolio, block):
    block = {**block, "scheme_id": str(portfolio.scheme_id)} if block else block
    with pytest.raises(ValueError):
        fund_block_today(db_session, user_id=portfolio.user_id, block=block, on=TODAY)
