import re
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models.enums import ImportStatus, PlanType, Relationship, SchemePlanType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import JournalNote, JournalNoteLink
from app.models.reference import NavHistory, Scheme
from app.models.user import HouseholdMember, User
from app.services.mira.guards import guard_blocks
from app.services.mira.order_check import check_order, read_order
import app.services.mira.order_check as order_mod


def _make_family(db, *, phone='+919000000061', name='Asha'):
    user = User(phone_number=phone, created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(
        user_id=user.id,
        name=name,
        relationship=Relationship.SELF,
        created_at=datetime.now(timezone.utc),
    )
    db.add(member)
    db.flush()
    return user, member


def _make_scheme(db, *, name='Dawn Equity Direct Growth', base_name='Dawn Equity', amfi=880001,
                 plan_type=SchemePlanType.DIRECT, family_key='dawn-equity'):
    scheme = Scheme(
        name=name,
        base_name=base_name,
        amfi_code=amfi,
        amc_name='Dawn AMC',
        sebi_category='Equity',
        plan_type=plan_type,
        family_key=family_key,
    )
    db.add(scheme)
    db.flush()
    return scheme


def _add_holding(db, member, scheme, *, folio_number='123456/78', units=Decimal('100.000'),
                 nav=Decimal('50.0000'), on=date(2026, 12, 29)):
    from app.models.transaction import Transaction
    folio = Folio(
        household_member_id=member.id,
        scheme_id=scheme.id,
        folio_number=folio_number,
        plan_type=PlanType.DIRECT if scheme.plan_type == SchemePlanType.DIRECT else PlanType.REGULAR,
        last_seen_as_of=on,
    )
    db.add(folio)
    db.flush()
    imp = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=datetime.now(timezone.utc))
    db.add(imp)
    db.flush()
    txn = Transaction(
        folio_id=folio.id,
        import_id=imp.id,
        type=TransactionType.PURCHASE,
        date=date(2025, 1, 10),
        amount=units * nav,
        units=units,
        nav=nav,
    )
    db.add(txn)
    if db.get(NavHistory, (scheme.id, on)) is None:
        db.add(NavHistory(scheme_id=scheme.id, date=on, nav=nav))
    db.flush()
    return folio


def test_sell_shows_what_you_would_receive(db_session, monkeypatch):
    user, member = _make_family(db_session)
    scheme = _make_scheme(db_session, amfi=880002)
    folio = _add_holding(db_session, member, scheme, folio_number='98765432', units=Decimal('200.000'))

    seen = []

    def fake_whatif(db, request):
        seen.append(request)
        return SimpleNamespace(
            costs=SimpleNamespace(
                sale_value='10000',
                exit_load='100',
                stt='1',
                tax_total='200',
                stamp_duty='5',
                reinvestable='9694',
            ),
            withheld=None,
            blocked=[],
        )

    monkeypatch.setattr(order_mod, 'run_whatif', fake_whatif)
    monkeypatch.setattr(order_mod, 'exit_load_for', lambda db, sid, on: 'none')

    sheet = check_order(
        db_session,
        user,
        lines=['Redeem', 'Dawn Equity Direct Growth', 'Folio 98765432', '₹१०,०००', 'Confirm'],
        today=date(2026, 12, 29),
    )
    assert seen and seen[0].sells[0].folio_id == folio.id
    assert seen[0].sells[0].value == Decimal('10000')
    fig = next(b for b in sheet.right if b.type == 'figure')
    # 10000 - 100 - 1 - 200 = 9699 (no stamp duty of a new purchase)
    assert fig.value == '₹9,699'
    rows_block = next(b for b in sheet.right if b.type == 'rows')
    assert any('exit load' in r.label.lower() for r in rows_block.rows)
    assert any(r.mark == 'ok' for r in rows_block.rows)


def test_regular_plan_when_direct_is_held(db_session):
    user, member = _make_family(db_session, phone='+919000000062')
    direct = _make_scheme(db_session, name='Horizon Equity Direct Growth', base_name='Horizon Equity',
                          amfi=880003, plan_type=SchemePlanType.DIRECT, family_key='horizon-eq')
    regular = _make_scheme(db_session, name='Horizon Equity Regular Growth', base_name='Horizon Equity',
                           amfi=880004, plan_type=SchemePlanType.REGULAR, family_key='horizon-eq')
    _add_holding(db_session, member, direct, folio_number='11223344')

    sheet = check_order(
        db_session,
        user,
        lines=['Buy', regular.name, '₹5,000', 'Invest Now'],
        today=date(2026, 12, 29),
    )
    rows_block = next(b for b in sheet.right if b.type == 'rows')
    assert any('direct plan' in r.label.lower() for r in rows_block.rows)


def test_sip_on_the_heavy_day(db_session, monkeypatch):
    user, member = _make_family(db_session, phone='+919000000063')
    scheme = _make_scheme(db_session, name='Calm Index Direct Growth', base_name='Calm Index', amfi=880005)
    monkeypatch.setattr(order_mod, '_heavy_day_total', lambda db, u, d, on: Decimal('25000') if d == 5 else None)

    sheet = check_order(
        db_session,
        user,
        lines=['Start SIP', 'Calm Index Direct Growth', '₹5,000', 'Every 5th of month'],
        today=date(2026, 12, 29),
    )
    rows_block = next(b for b in sheet.right if b.type == 'rows')
    assert any('₹25,000' in r.label and '5' in r.label for r in rows_block.rows)


@pytest.mark.parametrize('lines', [
    ['Pay using Debit Card', '4111 2222 3333 4444', 'CVV 123', 'Expiry 08/29'],
    ['Enter OTP 482910 sent to your phone', 'Resend OTP'],
    ['Enter UPI PIN', 'Pay ₹10,000'],
])
def test_payment_or_card_or_otp_screen_is_not_read(db_session, lines):
    user, _ = _make_family(db_session, phone='+919000000064')
    parsed = read_order(lines)
    assert parsed.kind == 'payment'
    assert parsed.fund is None and parsed.amount is None and parsed.folio_tail is None

    sheet = check_order(db_session, user, lines=lines, today=date(2026, 12, 29))
    dumped = sheet.model_dump_json()
    assert 'crop' in dumped.lower()
    assert any(f.key in ('card', 'otp') for f in (sheet.fields or []))
    for forbidden in ('4111', '2222', '3333', '4444', '482910', '10,000', '123'):
        assert forbidden not in dumped


def test_own_note_is_shown(db_session):
    user, member = _make_family(db_session, phone='+919000000065')
    scheme = _make_scheme(db_session, name='Oak Value Direct Growth', base_name='Oak Value', amfi=880006)
    _add_holding(db_session, member, scheme, folio_number='55667788')
    note = JournalNote(
        user_id=user.id,
        type='fund_note',
        title='Keep for 5 years',
        body_json={'type': 'doc', 'content': []},
        body_text='Keep for 5 years for house goal',
        note_date=date(2026, 11, 15),
    )
    db_session.add(note)
    db_session.flush()
    db_session.add(JournalNoteLink(note_id=note.id, kind='scheme', target_id=str(scheme.id)))
    db_session.flush()

    sheet = check_order(
        db_session,
        user,
        lines=['Redeem', 'Oak Value Direct Growth', '₹5,000'],
        today=date(2026, 12, 29),
    )
    quotes = [b for b in sheet.left if b.type == 'quote']
    assert quotes and 'Keep for 5 years' in quotes[0].text


def test_not_enough_units(db_session):
    user, member = _make_family(db_session, phone='+919000000066')
    scheme = _make_scheme(db_session, name='River Midcap Direct Growth', base_name='River Midcap', amfi=880007)
    _add_holding(db_session, member, scheme, folio_number='33445566', units=Decimal('10.000'))

    sheet = check_order(
        db_session,
        user,
        lines=['Redeem', 'River Midcap Direct Growth', 'Folio 33445566', '25 units'],
        today=date(2026, 12, 29),
    )
    rows_block = next(b for b in sheet.right if b.type == 'rows')
    assert any(r.mark == 'x' and 'less' in r.label.lower() for r in rows_block.rows)


def test_unsure_fund_asks(db_session, monkeypatch):
    user, _ = _make_family(db_session, phone='+919000000067')
    monkeypatch.setattr(
        order_mod,
        'find_funds',
        lambda db, u, q: SimpleNamespace(
            kind='choose',
            options=(
                SimpleNamespace(key='f1', label='Alpha Equity Direct Growth'),
                SimpleNamespace(key='f2', label='Alpha Equity Regular Growth'),
            ),
        ),
    )
    sheet = check_order(
        db_session,
        user,
        lines=['Buy', 'Alpha Equity', '₹5,000'],
        today=date(2026, 12, 29),
    )
    fund_field = next(f for f in (sheet.fields or []) if f.key == 'fund')
    assert fund_field.unsure is True
    assert fund_field.options and len(fund_field.options) == 2
    rows_block = next(b for b in sheet.right if b.type == 'rows')
    assert any(r.mark == 'ask' for r in rows_block.rows)


def test_no_buy_sell_wait_word_as_advice(db_session):
    user, member = _make_family(db_session, phone='+919000000068')
    scheme = _make_scheme(db_session, name='Pine Debt Direct Growth', base_name='Pine Debt', amfi=880008)
    _add_holding(db_session, member, scheme, folio_number='77889900')
    sheet = check_order(
        db_session,
        user,
        lines=['Redeem', 'Pine Debt Direct Growth', '₹1,000'],
        today=date(2026, 12, 29),
    )
    assert guard_blocks(sheet.left) and guard_blocks(sheet.right)
    advice_re = re.compile(r'\b(?:you should|must|avoid|wait before|don\'t buy|don\'t sell)\b', re.I)
    for block in [*sheet.left, *sheet.right]:
        assert not advice_re.search(block.plain)


def test_folio_of_another_member_is_said_not_shown(db_session):
    user, member = _make_family(db_session, phone='+919000000069', name='Asha')
    child = HouseholdMember(
        user_id=user.id,
        name='Rohan',
        relationship=Relationship.CHILD,
        created_at=datetime.now(timezone.utc),
    )
    other_user, other_member = _make_family(db_session, phone='+919000000070', name='Vikram')
    db_session.add(child)
    db_session.flush()
    scheme = _make_scheme(db_session, name='Cedar Flexi Direct Growth', base_name='Cedar Flexi', amfi=880009)
    _add_holding(db_session, other_member, scheme, folio_number='44556677', units=Decimal('500.000'))
    _add_holding(db_session, child, scheme, folio_number='88776655', units=Decimal('300.000'))

    for hidden_folio in ('6677', '6655'):
        sheet = check_order(
            db_session,
            user,
            lines=['Redeem', 'Cedar Flexi Direct Growth', f'Folio {hidden_folio}', '₹5,000'],
            today=date(2026, 12, 29),
        )
        dumped = sheet.model_dump_json()
        assert 'Vikram' not in dumped and 'Rohan' not in dumped
        assert not any(b.type == 'figure' for b in sheet.right)
        rows_block = next(b for b in sheet.right if b.type == 'rows')
        assert any(r.mark == 'x' and 'not one of yours' in r.label.lower() for r in rows_block.rows)
