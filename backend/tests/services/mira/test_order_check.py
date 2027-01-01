import re
from datetime import date, datetime, timezone
from decimal import Decimal
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations

from app.models.enums import ImportStatus, PlanType, Relationship, SchemePlanType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import JournalNote, JournalNoteLink
from app.models.mira import MiraOutgoing
from app.models.reference import NavHistory, Scheme, SchemeFacts
from app.models.tax import MemberTaxProfile
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import encrypt_bytes
from app.services.import_.facts import write_fact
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
    db.flush()
    db.add(TransactionImport(transaction_id=txn.id, transaction_date=txn.date, import_id=imp.id))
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


def test_sip_on_the_heavy_day(db_session):
    user, _ = _make_family(db_session, phone='+919000000063')
    _make_scheme(db_session, name='Calm Index Direct Growth', base_name='Calm Index', amfi=880005)
    db_session.add(
        MiraOutgoing(
            user_id=user.id,
            label='Home EMI',
            amount_encrypted=encrypt_bytes(b'25000'),
            frequency='monthly',
            next_date=date(2026, 12, 5),
            source='manual',
        )
    )
    db_session.flush()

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
    ['Card 3782 822463 10005', 'Pay ₹10,000'],
    ['Enter the code sent to your mobile', '123456'],
    ['Verify', '482910'],
    ['कोड दर्ज करें', '654321'],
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


def test_own_note_is_shown(db_session, monkeypatch):
    monkeypatch.setattr(order_mod, 'load_status', lambda *a: SimpleNamespace(language='en', consent={'mira_journal': 'given'}))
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


def test_amount_and_units_labels_and_ambiguity():
    # "Amount 10,000" without ₹ is read; NAV/Current value/Available units/Balance are ignored.
    order = read_order([
        'Redeem',
        'Dawn Equity Direct Growth',
        'NAV ₹120.50',
        'Current value ₹80,000',
        'Available units 650',
        'Balance 650 units',
        'Amount 10,000',
    ])
    assert order.amount == Decimal('10000')
    assert 'amount' not in order.unsure

    # Two amount candidates -> unsure
    two = read_order(['Redeem', 'Dawn Equity Direct Growth', 'Amount ₹5,000', 'Redeem ₹10,000'])
    assert two.amount is None
    assert 'amount' in two.unsure

    # Lone number without a label -> unsure
    bare = read_order(['Redeem', 'Dawn Equity Direct Growth', '10,000'])
    assert bare.amount is None
    assert 'amount' in bare.unsure


def test_real_run_whatif_with_seeded_tax_rules(db_session):
    path = Path(__file__).resolve().parents[3] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
    spec = importlib.util.spec_from_file_location('order_tax_seed', path)
    seed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed)
    seed.op = Operations(MigrationContext.configure(db_session.connection()))
    seed.upgrade()

    user, member = _make_family(db_session, phone='+919000000073', name='Asha')
    db_session.add(MemberTaxProfile(member_id=member.id, regime='new', slab_rate=Decimal('0.30'),
                                    income_band='up_to_50l', residency='resident'))
    scheme = _make_scheme(db_session, name='Verdant Flexi Direct Growth', base_name='Verdant Flexi', amfi=880010)
    scheme.sebi_category = 'Equity Scheme - Flexi Cap Fund'
    db_session.add(SchemeFacts(
        scheme_id=scheme.id,
        extraction_status='extracted',
        exit_load=[{'pct': '1', 'days_max': 365}, {'pct': '0', 'days_max': None}],
    ))
    _add_holding(db_session, member, scheme, folio_number='11122233', units=Decimal('500.000'),
                 nav=Decimal('50.0000'), on=date(2026, 11, 20))

    sheet = check_order(
        db_session,
        user,
        lines=['Redeem', 'Verdant Flexi Direct Growth', 'Folio 11122233', 'Amount 10,000'],
        today=date(2026, 11, 20),
    )
    fig = next(b for b in sheet.right if b.type == 'figure')
    assert fig.value.startswith('₹')
    assert 'Asha' in (fig.caption or '')


def test_whatif_withheld_and_blocked_reasons_are_named(db_session):
    user, member = _make_family(db_session, phone='+919000000074', name='Meera')
    elss = Scheme(
        name='TaxSaver ELSS Direct Growth',
        base_name='TaxSaver ELSS',
        amfi_code=880011,
        amc_name='TaxSaver AMC',
        sebi_category='Equity Scheme - ELSS',
        plan_type=SchemePlanType.DIRECT,
    )
    db_session.add(elss)
    db_session.flush()
    folio = _add_holding(db_session, member, elss, folio_number='55443322', units=Decimal('100.000'),
                         nav=Decimal('100.0000'), on=date(2026, 11, 20))
    write_fact(db_session, folio_id=folio.id, fact='lien', state='known', value=True, reason=None,
               source='cas_cams', as_of=date(2026, 11, 20), import_id=None)

    # Without seeded tax rules, run_whatif returns withheld='tax_rule_missing'
    sheet = check_order(
        db_session,
        user,
        lines=['Redeem', elss.name, 'Folio 55443322', 'Amount 5,000'],
        today=date(2026, 11, 20),
    )
    assert not any(b.type == 'figure' for b in sheet.right)
    rows_block = next(b for b in sheet.right if b.type == 'rows')
    assert any('tax' in r.label.lower() for r in rows_block.rows)


def test_folio_must_be_of_this_fund_and_two_adults_ask_whose(db_session):
    user, asha = _make_family(db_session, phone='+919000000075', name='Asha')
    vikram = HouseholdMember(
        user_id=user.id,
        name='Vikram',
        relationship=Relationship.SPOUSE,
        created_at=datetime.now(timezone.utc),
    )
    db_session.add(vikram)
    db_session.flush()

    fund_a = _make_scheme(db_session, name='Maple Equity Direct Growth', base_name='Maple Equity', amfi=880012)
    fund_b = _make_scheme(db_session, name='Banyan Equity Direct Growth', base_name='Banyan Equity', amfi=880013)
    _add_holding(db_session, asha, fund_a, folio_number='10009999', units=Decimal('100.000'))
    _add_holding(db_session, asha, fund_b, folio_number='20001111', units=Decimal('100.000'))
    _add_holding(db_session, vikram, fund_b, folio_number='30001111', units=Decimal('100.000'))

    # Folio 9999 belongs to fund_a, not fund_b -> rejected as not one of yours for this fund
    wrong_fund_sheet = check_order(
        db_session,
        user,
        lines=['Redeem', fund_b.name, 'Folio 9999', 'Amount 1,000'],
        today=date(2026, 12, 29),
    )
    rows_wrong = next(b for b in wrong_fund_sheet.right if b.type == 'rows')
    assert any(r.mark == 'x' for r in rows_wrong.rows)

    # Same last digits 1111 in two folios of fund_b -> asks
    ambig_sheet = check_order(
        db_session,
        user,
        lines=['Redeem', fund_b.name, 'Folio 1111', 'Amount 1,000'],
        today=date(2026, 12, 29),
    )
    folio_field = next(f for f in (ambig_sheet.fields or []) if f.key == 'folio')
    assert folio_field.unsure is True

    # No folio on screen and two adults hold fund_b -> asks whose_folio with person options
    ask_person_sheet = check_order(
        db_session,
        user,
        lines=['Redeem', fund_b.name, 'Amount 1,000'],
        today=date(2026, 12, 29),
    )
    person_field = next(f for f in (ask_person_sheet.fields or []) if f.key == 'person')
    assert person_field.unsure is True
    assert {o.label for o in (person_field.options or [])} == {'Asha', 'Vikram'}
    rows_ask = next(b for b in ask_person_sheet.right if b.type == 'rows')
    assert any('whose folio' in r.label.lower() for r in rows_ask.rows)


@pytest.mark.parametrize('lines,amount,units', [
    (['Redeem', 'Dawn Equity Direct Growth', 'Units to redeem: 25.5'], None, Decimal('25.5')),
    (['Redeem 50 units', 'Dawn Equity Direct Growth'], None, Decimal('50')),
    (['Buy', 'Dawn Equity Direct Growth', 'Current value', '₹2,50,000', 'NAV', '₹45.23', 'Amount', '10,000'], Decimal('10000'), None),
])
def test_only_the_number_of_the_order_is_read(lines, amount, units):
    order = read_order(lines)
    assert (order.amount, order.units, order.unsure) == (amount, units, ())


def test_a_code_far_from_its_words_is_still_a_payment_screen():
    assert read_order(['Verify', 'Enter the 6 digit code we sent', 'Code', '482913']).kind == 'payment'


def test_nothing_is_worked_out_from_an_unsure_amount(db_session, monkeypatch):
    user, member = _make_family(db_session, phone='+919000000081', name='Asha')
    scheme = _make_scheme(db_session, amfi=880081)
    _add_holding(db_session, member, scheme, folio_number='98765432', units=Decimal('200.000'))
    monkeypatch.setattr(order_mod, 'run_whatif', lambda *a: pytest.fail('must not run'))
    sheet = check_order(db_session, user, lines=['Redeem', scheme.name, 'Folio 98765432', '10,000'], today=date(2026, 12, 29))
    assert not [b for b in sheet.right if b.type == 'figure']


def test_a_chosen_folio_with_the_same_ending_is_kept(db_session):
    user, member = _make_family(db_session, phone='+919000000082', name='Asha')
    scheme = _make_scheme(db_session, amfi=880082)
    for number in ('11111234', '22221234'):
        _add_holding(db_session, member, scheme, folio_number=number, units=Decimal('200.000'))
    fields = {'action': 'Sell', 'fund': scheme.name, 'amount': '1000', 'folio': '22221234'}
    sheet = check_order(db_session, user, fields=fields, today=date(2026, 12, 29))
    folio = next(f for f in sheet.fields if f.key == 'folio')
    assert (folio.value, folio.unsure) == ('22221234', False)


def _two_plans(db):
    from app.services.explore.normalise import search_key
    user, member = _make_family(db)[:2]
    made = [_make_scheme(db, name=f'Nova Flexi Cap {plan} Growth', base_name='Nova Flexi Cap', amfi=881000 + i)
            for i, plan in enumerate(('Direct', 'Regular'))]
    for scheme, plan in zip(made, (SchemePlanType.DIRECT, SchemePlanType.REGULAR)):
        scheme.family_key, scheme.plan_type, scheme.search_key = 'nova-flexi', plan, search_key(scheme.name, scheme.amc_name)
    _add_holding(db, member, made[0])
    db.flush()
    return user, made


def test_the_regular_plan_of_a_fund_held_in_direct_is_found(db_session):
    from app.services.mira.resolve import find_funds
    user, (_, regular) = _two_plans(db_session)
    found = find_funds(db_session, user, 'Nova Flexi Cap Regular Growth')
    assert (found.kind, [o.key for o in found.options]) == ('one', [str(regular.id)])


def test_a_buy_screen_without_the_plan_asks_which_plan(db_session):
    user, made = _two_plans(db_session)
    def fund(kind):
        sheet = check_order(db_session, user, lines=[kind, 'Nova Flexi Cap', '₹5,000'], today=date(2026, 12, 29))
        return next(f for f in sheet.fields if f.key == 'fund')
    buy = fund('Buy')
    assert buy.unsure and {o.key for o in buy.options} == {str(s.id) for s in made}
    assert not fund('Redeem').unsure          # one can only sell what one holds


@pytest.mark.parametrize('typed,which', [('Nova Flexi Cap Direct Growth', 0), ('Nova Flexi Cap Regular Growth', 1), ('Nova Flexi Cap Regular', 1)])
def test_naming_the_plan_answers_the_question(db_session, typed, which):
    user, made = _two_plans(db_session)
    sheet = check_order(db_session, user, fields={'action': 'Buy', 'fund': typed, 'amount': '5000'}, today=date(2026, 12, 29))
    fund = next(f for f in sheet.fields if f.key == 'fund')
    assert (fund.value, fund.unsure) == (made[which].name, False)
