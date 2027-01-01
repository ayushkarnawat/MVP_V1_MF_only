import json
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest

from fastapi.testclient import TestClient

from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.enums import ImportStatus, PlanNameVariant, PlanType, Relationship, SchemePlanType, TransactionType
from app.models.folio import Folio, normalise_folio_key
from app.models.journal import JournalNote
from app.models.imports import Import
from app.models.mira import MiraJob
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import decrypt_bytes
from app.services.mira.compare_app import Line, explain_gap
from app.services.mira.errors import MiraError
from app.services.mira.jobs import store
from app.services.mira.jobs import engine
from app.services.mira.jobs.recipe import Source
from app.services.mira.picture_rows import rows_to_table
from app.services.mira.skills.base import SkillContext


@pytest.fixture
def portfolio_world(db_session):
    db = db_session
    user = User(phone_number='9000000401', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    me = HouseholdMember(user_id=user.id, name='Invented Investor', relationship=Relationship.SELF,
                         created_at=datetime.now(timezone.utc))
    db.add(me)
    db.flush()

    direct = Scheme(
        amfi_code='900001', isin='INF900001', name='Alpha Flexi Cap Fund - Direct Plan - Growth',
        base_name='Alpha Flexi Cap Fund', family_key='alpha-flexi', plan_type=SchemePlanType.DIRECT,
        plan_name_variant=PlanNameVariant.DIRECT, amc_name='Alpha AMC', sebi_category='Equity Scheme - Flexi Cap Fund',
    )
    regular = Scheme(
        amfi_code='900002', isin='INF900002', name='Alpha Flexi Cap Fund - Regular Plan - Growth',
        base_name='Alpha Flexi Cap Fund', family_key='alpha-flexi', plan_type=SchemePlanType.REGULAR,
        plan_name_variant=PlanNameVariant.REGULAR, amc_name='Alpha AMC', sebi_category='Equity Scheme - Flexi Cap Fund',
    )
    second = Scheme(
        amfi_code='900003', isin='INF900003', name='Beta Liquid Fund - Direct Plan - Growth',
        base_name='Beta Liquid Fund', family_key='beta-liquid', plan_type=SchemePlanType.DIRECT,
        plan_name_variant=PlanNameVariant.DIRECT, amc_name='Beta AMC', sebi_category='Debt Scheme - Liquid Fund',
    )
    db.add_all([direct, regular, second])
    db.flush()

    today = date(2026, 12, 20)
    older = date(2026, 12, 10)
    db.add_all([
        NavHistory(scheme_id=direct.id, date=today, nav=Decimal('100.00')),
        NavHistory(scheme_id=direct.id, date=older, nav=Decimal('98.00')),
        NavHistory(scheme_id=regular.id, date=today, nav=Decimal('95.00')),
        NavHistory(scheme_id=regular.id, date=older, nav=Decimal('93.00')),
        NavHistory(scheme_id=second.id, date=today, nav=Decimal('50.00')),
    ])

    f1 = Folio(household_member_id=me.id, scheme_id=direct.id, folio_number='1111/22',
               folio_key=normalise_folio_key('1111/22'), plan_type=PlanType.DIRECT)
    f2 = Folio(household_member_id=me.id, scheme_id=second.id, folio_number='3333/44',
               folio_key=normalise_folio_key('3333/44'), plan_type=PlanType.DIRECT)
    db.add_all([f1, f2])
    db.flush()

    imp = Import(household_member_id=me.id, status=ImportStatus.CONFIRMED, uploaded_at=datetime.now(timezone.utc))
    db.add(imp)
    db.flush()
    db.add_all([
        Transaction(folio_id=f1.id, import_id=imp.id, date=date(2025, 1, 1), type=TransactionType.PURCHASE,
                    amount=Decimal('10000.00'), units=Decimal('100.000'), nav=Decimal('100.00')),
        Transaction(folio_id=f2.id, import_id=imp.id, date=date(2025, 1, 1), type=TransactionType.PURCHASE,
                    amount=Decimal('2500.00'), units=Decimal('50.000'), nav=Decimal('50.00')),
    ])
    db.commit()
    ctx = SkillContext(db=db, user=user, member_ids=[me.id], member_label='you', today=today, language='en')
    return db, user, me, ctx


def test_causes_add_up_to_the_paisa(portfolio_world):
    _, _, _, ctx = portfolio_world
    # Unifolio total: Alpha 100 * 100 = 10000.00, Beta 50 * 50 = 2500.00 -> 12500.00
    # Other app: Alpha Regular on older date (100 * 93 = 9300.00, minus 2 units = 9114.00) and Beta is missing
    other = [
        Line(
            fund='Alpha Flexi Cap Fund - Regular Plan - Growth',
            value=Decimal('9114.37'),
            units=Decimal('98.000'),
            nav=Decimal('93.00'),
            as_of=date(2026, 12, 10),
            plan_type='regular',
        ),
    ]
    causes = explain_gap(ctx, other)
    expected_gap = Decimal('12500.00') - Decimal('9114.37')
    assert sum((c.amount for c in causes), Decimal('0.00')) == expected_gap
    whys = [c.why for c in causes]
    assert any('not in the other app' in w for w in whys)
    assert any('regular plan' in w for w in whys)
    assert any('prices of' in w for w in whys)
    assert any('units' in w.lower() for w in whys)


def test_unexplained_part_is_shown(portfolio_world):
    _, _, _, ctx = portfolio_world
    other = [
        Line(fund='Alpha Flexi Cap Fund - Direct Plan - Growth', value=Decimal('9950.00'), units=Decimal('100.000')),
        Line(fund='Beta Liquid Fund - Direct Plan - Growth', value=Decimal('2500.00'), units=Decimal('50.000')),
    ]
    causes = explain_gap(ctx, other)
    assert len(causes) == 1
    assert causes[0].amount == Decimal('50.00')
    assert "can't explain" in causes[0].why.lower()


def test_unclear_digit_is_marked_and_blocks_yes(portfolio_world):
    db, user, _, _ = portfolio_world
    rows = [
        {'text': 'Alpha Flexi Cap', 'box': [[10, 10], [150, 10], [150, 30], [10, 30]], 'confidence': 0.96},
        {'text': '₹10,000', 'box': [[200, 10], [280, 10], [280, 30], [200, 30]], 'confidence': 0.62},
    ]
    job = engine.start(db, user, Source('holdings', rows=rows))
    assert job.status == 'needs'
    assert job.needs is not None and job.needs.kind == 'field'
    assert job.fields[0].unsure is True
    with pytest.raises(MiraError, match='busy'):
        engine.confirm(db, user, job.id)
    fixed = engine.change(db, user, job.id, {'fields': {job.fields[0].key: '10000'}})
    assert fixed.status == 'ready'
    assert fixed.fields[0].unsure is False


def test_pan_and_account_numbers_are_masked_on_arrival(portfolio_world):
    db, user, _, _ = portfolio_world
    rows = [
        {'text': 'PAN ABCDE1234K Account 123456789012', 'box': [10, 10, 200, 20], 'confidence': 0.95},
        {'text': 'Alpha Flexi Cap', 'box': [10, 40, 150, 20], 'confidence': 0.95},
        {'text': '₹10,000', 'box': [200, 40, 80, 20], 'confidence': 0.95},
    ]
    job = engine.start(db, user, Source('holdings', rows=rows))
    dumped = job.model_dump_json()
    assert 'ABCDE1234K' not in dumped
    assert '123456789012' not in dumped
    payload = decrypt_bytes(json.loads(db.get(MiraJob, UUID(job.id)).preview_encrypted)['payload'])
    assert b'ABCDE1234K' not in payload
    assert b'123456789012' not in payload


def test_two_columns_that_wrap():
    lines = [
        {'text': 'Alpha Flexi Cap Fund', 'box': [[10, 10], [180, 10], [180, 30], [10, 30]], 'confidence': 0.95},
        {'text': '100.000', 'box': [[200, 10], [260, 10], [260, 30], [200, 30]], 'confidence': 0.95},
        {'text': '₹10,000', 'box': [[280, 10], [350, 10], [350, 30], [280, 30]], 'confidence': 0.95},
        {'text': 'Direct Plan Growth', 'box': [[10, 36], [160, 36], [160, 56], [10, 56]], 'confidence': 0.95},
    ]
    table = rows_to_table(lines)
    assert len(table.rows) == 1
    assert table.rows[0]['fund'] == 'Alpha Flexi Cap Fund Direct Plan Growth'
    assert table.rows[0]['units'] == '100.000'
    assert table.rows[0]['value'] == '10000.00'


def test_hindi_digits():
    lines = [
        {'text': 'Alpha Flexi Cap', 'x': 10, 'y': 10, 'w': 120, 'h': 20, 'sure': True},
        {'text': '₹१,००,०००', 'x': 200, 'y': 10, 'w': 90, 'h': 20, 'sure': True},
    ]
    table = rows_to_table(lines)
    assert len(table.rows) == 1
    assert table.rows[0]['value'] == '100000.00'


def test_nothing_about_the_picture_is_stored(portfolio_world):
    db, user, _, _ = portfolio_world
    rows = [
        {'text': 'Fund', 'box': [[10, 0], [150, 0], [150, 10], [10, 10]], 'confidence': 0.99},
        {'text': 'Units', 'box': [[180, 0], [240, 0], [240, 10], [180, 10]], 'confidence': 0.99},
        {'text': 'Current Value', 'box': [[260, 0], [340, 0], [340, 10], [260, 10]], 'confidence': 0.99},
        {'text': 'Alpha Flexi Cap', 'box': [[10, 20], [150, 20], [150, 40], [10, 40]], 'confidence': 0.95},
        {'text': '100.000', 'box': [[180, 20], [240, 20], [240, 40], [180, 40]], 'confidence': 0.95},
        {'text': '₹10,000', 'box': [[260, 20], [340, 20], [340, 40], [260, 40]], 'confidence': 0.95},
    ]
    job = engine.start(db, user, Source('holdings', rows=rows))
    done = engine.confirm(db, user, job.id)
    assert done.status == 'done'
    assert db.query(Transaction).count() == 2  # unchanged; holdings recipe creates no transactions
    assert db.query(JournalNote).count() == 1
    stored = db.get(MiraJob, UUID(job.id))
    assert stored.source is None
    decrypted = json.dumps(store.serialize(store.unseal(stored.preview_encrypted))).encode()      # opened fully, both layers
    assert b'confidence' not in decrypted
    assert b'box' not in decrypted


def test_two_pictures_never_join_into_one_row():
    lines = [
        {'picture': 0, 'text': 'Fund', 'x': 10, 'y': 0, 'w': 100, 'h': 15, 'sure': True},
        {'picture': 0, 'text': 'Current Value', 'x': 200, 'y': 0, 'w': 100, 'h': 15, 'sure': True},
        {'picture': 0, 'text': 'Alpha Fund', 'x': 10, 'y': 30, 'w': 100, 'h': 15, 'sure': True},
        {'picture': 0, 'text': '10000', 'x': 200, 'y': 30, 'w': 80, 'h': 15, 'sure': True},
        {'picture': 1, 'text': 'Fund', 'x': 10, 'y': 0, 'w': 100, 'h': 15, 'sure': True},
        {'picture': 1, 'text': 'Current Value', 'x': 200, 'y': 0, 'w': 100, 'h': 15, 'sure': True},
        {'picture': 1, 'text': 'Direct Plan', 'x': 10, 'y': 30, 'w': 100, 'h': 15, 'sure': True},
        {'picture': 1, 'text': '5000', 'x': 200, 'y': 30, 'w': 80, 'h': 15, 'sure': True},
    ]
    table = rows_to_table(lines)
    assert len(table.rows) == 2
    assert table.rows[0]['fund'] == 'Alpha Fund'
    assert table.rows[1]['fund'] == 'Direct Plan'


def test_columns_by_headings_and_hindi_and_invested_never_value():
    # Without headings -> unsure
    no_head = rows_to_table([
        {'text': 'Alpha Fund', 'x': 10, 'y': 10, 'w': 100, 'h': 15, 'sure': True},
        {'text': '10000', 'x': 200, 'y': 10, 'w': 80, 'h': 15, 'sure': True},
    ])
    assert no_head.rows[0]['unsure'] is True

    # Invested and P&L are never the value; 1.42 L, 2.5 Cr, लाख, करोड़ work; 1,0000 is unsure
    with_head = rows_to_table([
        {'text': 'स्कीम', 'x': 10, 'y': 0, 'w': 80, 'h': 15, 'sure': True},
        {'text': 'निवेश', 'x': 120, 'y': 0, 'w': 80, 'h': 15, 'sure': True},
        {'text': 'लाभ', 'x': 220, 'y': 0, 'w': 80, 'h': 15, 'sure': True},
        {'text': 'वर्तमान मूल्य', 'x': 320, 'y': 0, 'w': 100, 'h': 15, 'sure': True},
        {'text': 'Fund A', 'x': 10, 'y': 30, 'w': 80, 'h': 15, 'sure': True},
        {'text': '1.42 L', 'x': 120, 'y': 30, 'w': 80, 'h': 15, 'sure': True},
        {'text': '2.5 Cr', 'x': 220, 'y': 30, 'w': 80, 'h': 15, 'sure': True},
        {'text': '3 लाख', 'x': 320, 'y': 30, 'w': 100, 'h': 15, 'sure': True},
        {'text': 'Fund B', 'x': 10, 'y': 60, 'w': 80, 'h': 15, 'sure': True},
        {'text': '1,0000', 'x': 320, 'y': 60, 'w': 100, 'h': 15, 'sure': True},
    ])
    assert with_head.rows[0]['value'] == '300000.00'
    assert with_head.rows[0]['unsure'] is False
    assert with_head.rows[1]['unsure'] is True

    invested_only = rows_to_table([
        {'text': 'Fund', 'x': 10, 'y': 0, 'w': 80, 'h': 15, 'sure': True},
        {'text': 'Invested', 'x': 120, 'y': 0, 'w': 80, 'h': 15, 'sure': True},
        {'text': 'P&L', 'x': 220, 'y': 0, 'w': 80, 'h': 15, 'sure': True},
        {'text': 'Fund C', 'x': 10, 'y': 30, 'w': 80, 'h': 15, 'sure': True},
        {'text': '10000', 'x': 120, 'y': 30, 'w': 80, 'h': 15, 'sure': True},
        {'text': '500', 'x': 220, 'y': 30, 'w': 80, 'h': 15, 'sure': True},
    ])
    assert invested_only.rows[0]['value'] is None
    assert invested_only.rows[0]['unsure'] is True


def test_check_table_cells_warn_and_independent_corrections(portfolio_world):
    db, user, _, _ = portfolio_world
    rows = [
        {'text': 'Fund', 'x': 10, 'y': 0, 'w': 100, 'h': 15, 'confidence': 0.99},
        {'text': 'Units', 'x': 150, 'y': 0, 'w': 80, 'h': 15, 'confidence': 0.99},
        {'text': 'Current Value', 'x': 260, 'y': 0, 'w': 100, 'h': 15, 'confidence': 0.99},
        {'text': 'Alpha Flexi', 'x': 10, 'y': 30, 'w': 100, 'h': 15, 'confidence': 0.50},
        {'text': '100', 'x': 150, 'y': 30, 'w': 80, 'h': 15, 'confidence': 0.50},
        {'text': '10000', 'x': 260, 'y': 30, 'w': 100, 'h': 15, 'confidence': 0.50},
    ]
    job = engine.start(db, user, Source('holdings', rows=rows))
    table_block = next(b for b in job.blocks if b.type == 'rows')
    assert table_block.rows[0].warn is True
    assert table_block.rows[0].cells == ['100', '10000.00']
    # Correcting fund leaves units and value unsure
    after_fund = engine.change(db, user, job.id, {'fields': {'row_0_fund': 'Alpha Flexi Cap'}})
    assert after_fund.status == 'needs'
    after_units = engine.change(db, user, job.id, {'fields': {'row_0_units': '100'}})
    assert after_units.status == 'needs'
    after_value = engine.change(db, user, job.id, {'fields': {'row_0_value': '10000'}})
    assert after_value.status == 'ready'


def test_compare_sheet_route_before_and_after_yes(portfolio_world):
    db, user, _, _ = portfolio_world
    rows = [
        {'text': 'Fund', 'x': 10, 'y': 0, 'w': 120, 'h': 15, 'confidence': 0.99},
        {'text': 'Units', 'x': 160, 'y': 0, 'w': 80, 'h': 15, 'confidence': 0.99},
        {'text': 'Current Value', 'x': 260, 'y': 0, 'w': 100, 'h': 15, 'confidence': 0.99},
        {'text': 'Alpha Flexi Cap Fund - Direct Plan - Growth', 'x': 10, 'y': 30, 'w': 140, 'h': 15, 'confidence': 0.99},
        {'text': '100.000', 'x': 160, 'y': 30, 'w': 80, 'h': 15, 'confidence': 0.99},
        {'text': '9950', 'x': 260, 'y': 30, 'w': 100, 'h': 15, 'confidence': 0.99},
    ]
    job = engine.start(db, user, Source('holdings', rows=rows))
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[consented_user] = lambda: user
    try:
        client = TestClient(app)
        before_resp = client.get(f'/mira/sheets/compare?id={job.id}')
        assert before_resp.status_code == 200
        before_sheet = before_resp.json()
        assert before_sheet['left'][0]['rows'][0]['value'] == '₹9,950'
        assert before_sheet['right'][0]['type'] == 'figure'

        done = engine.confirm(db, user, job.id)
        assert any(b.type == 'next' and any(i.do.kind == 'sheet' and i.do.sheet == 'compare' for i in b.items) for b in done.blocks)
        after_resp = client.get(f'/mira/sheets/compare?id={done.id}')
        assert after_resp.status_code == 200
        after_sheet = after_resp.json()
        assert after_sheet['left'][0]['rows'][0]['value'] == '₹9,950'
    finally:
        app.dependency_overrides.clear()


def test_compare_sums_same_fund_across_people_and_folios(portfolio_world):
    db, user, _, _ = portfolio_world
    spouse = HouseholdMember(
        user_id=user.id, name='Spouse Investor', relationship=Relationship.SPOUSE,
        created_at=datetime.now(timezone.utc),
    )
    db.add(spouse)
    db.flush()
    direct = db.query(Scheme).filter(Scheme.amfi_code == '900001').one()
    f3 = Folio(
        household_member_id=spouse.id, scheme_id=direct.id, folio_number='5555/66',
        folio_key=normalise_folio_key('5555/66'), plan_type=PlanType.DIRECT,
    )
    db.add(f3)
    db.flush()
    imp = Import(household_member_id=spouse.id, status=ImportStatus.CONFIRMED, uploaded_at=datetime.now(timezone.utc))
    db.add(imp)
    db.flush()
    db.add(Transaction(
        folio_id=f3.id, import_id=imp.id, date=date(2025, 1, 1), type=TransactionType.PURCHASE,
        amount=Decimal('5000.00'), units=Decimal('50.000'), nav=Decimal('100.00'),
    ))
    db.commit()

    ctx = SkillContext(db=db, user=user, member_ids=None, member_label='family', today=date(2026, 12, 20), language='en')
    other = [
        Line(fund='Alpha Flexi Cap Fund - Direct Plan - Growth', value=Decimal('15000.00'), units=Decimal('150.000')),
        Line(fund='Beta Liquid Fund - Direct Plan - Growth', value=Decimal('2500.00'), units=Decimal('50.000')),
    ]
    causes = explain_gap(ctx, other)
    assert causes == []


def _cell(text, x, y, w=100):
    return {'picture': 0, 'text': text, 'x': x, 'y': y, 'w': w, 'h': 15, 'sure': True}


def test_a_fund_name_is_never_a_heading():
    from app.services.mira.picture_rows import rows_to_table
    table = rows_to_table([
        _cell('Fund', 10, 0), _cell('Current Value', 200, 0),
        _cell('Alpha Flexi Cap Fund', 10, 30), _cell('₹10,000', 200, 60, 80),
        _cell('Navi Nifty 50 Index', 10, 90), _cell('₹5,000', 200, 90, 80),
    ])
    assert [(r['fund'], r['value']) for r in table.rows] == [('Alpha Flexi Cap Fund', '10000.00'), ('Navi Nifty 50 Index', '5000.00')]


def test_invested_and_nav_columns_are_not_the_value():
    from app.services.mira.picture_rows import rows_to_table
    table = rows_to_table([
        _cell('Scheme name', 10, 0), _cell('Invested value', 200, 0), _cell('Current NAV', 400, 0), _cell('Current value', 600, 0),
        _cell('Alpha Fund', 10, 30), _cell('9,000', 200, 30), _cell('98.50', 400, 30), _cell('12,000', 600, 30),
    ])
    assert [(r['fund'], r['value']) for r in table.rows] == [('Alpha Fund', '12000.00')]


def test_a_number_typed_into_the_saved_table_is_read():
    from app.services.mira.compare_app import _read_number
    assert _read_number('₹10,000') == Decimal('10000')
    assert _read_number('about ten') is None
    assert _read_number('-') is None


def test_direct_and_regular_of_one_fund_stay_apart_only_when_the_other_app_names_them():
    from types import SimpleNamespace
    from app.services.mira.compare_app import Line, _several_plans
    held = [SimpleNamespace(scheme_name='Alpha Fund Direct Growth', scheme_id='1', plan_type=None),
            SimpleNamespace(scheme_name='Alpha Fund Regular Growth', scheme_id='2', plan_type=None)]
    assert _several_plans(held, [Line('Alpha Fund Direct', Decimal('1'))]) == ({'alpha'}, set())
    assert _several_plans(held, [Line('Alpha Fund', Decimal('1'))]) == (set(), {'alpha'})


def _line(text, x, y, w=140):
    return {'text': text, 'x': x, 'y': y, 'w': w, 'h': 16, 'sure': True}


@pytest.mark.parametrize('text, hidden', [
    ('Phone 9876543210', '9876543210'), ('+91 98765 43210', '98765'), ('Mobile: 09876543210', '9876543210'),
    ('मोबाइल ९८७६५४३२१०', '9876543210'), ('Call 98765-43210 now', '43210'),
])
def test_a_phone_number_is_masked(text, hidden):
    from app.services.mira.picture_rows import mask_sensitive_digits
    out = mask_sensitive_digits(text)
    assert hidden not in out and '•' in out


@pytest.mark.parametrize('text', ['Folio 9876543210', 'फ़ोलियो 9876543210', '₹98,76,543.21', '9876543210.50', 'Units 987.654', '₹9876543210'])
def test_a_folio_or_an_amount_is_no_phone_number(text):
    from app.services.mira.picture_rows import mask_sensitive_digits
    assert '•' not in mask_sensitive_digits(text)


def test_private_lines_and_titles_never_join_a_fund_name():
    from app.services.mira.picture_rows import rows_to_table
    lines = [_line('PAN ABCDE1234K', 10, 2), _line('My portfolio', 10, 22), _line('Fund', 10, 50), _line('Current Value', 240, 50),
             _line('Nova Flexi Cap', 10, 85), _line('₹1,20,000', 240, 85)]
    text = str(rows_to_table(lines))
    assert 'Nova Flexi Cap' in text and 'My portfolio' not in text and 'PAN' not in text and 'ABCDE' not in text


def test_two_funds_without_a_value_column_stay_two_rows():
    from app.services.mira.picture_rows import _picture_rows
    lines = [_line('Fund', 10, 30), _line('Invested', 200, 30, 80), _line('Profit', 320, 30, 80),
             _line('Nova Flexi Cap', 10, 65), _line('₹1,00,000', 200, 65, 80), _line('₹5,000', 320, 65, 80),
             _line('Dawn Mid Cap', 10, 100), _line('₹2,00,000', 200, 100, 80), _line('₹9,000', 320, 100, 80)]
    rows = _picture_rows(lines)
    assert [r['fund'] for r in rows] == ['Nova Flexi Cap', 'Dawn Mid Cap']
    assert all(r['value'] is None and r['unsure'] for r in rows)


@pytest.mark.parametrize('text', [
    'Mob.9876543210', 'Ph.9876543210', 'No.9876543210', 'Mobile,9876543210', 'Mobile 987-654-3210', 'Ph: 9876 543210', '98765 43210',
    'Folio 12 Mobile 9876543210', 'मोबाइल ९८७६५४३२१०', '+91 98765 43210',
])
def test_every_way_to_write_a_mobile_number_is_hidden(text):
    from app.services.mira.picture_rows import mask_sensitive_digits
    import re
    assert not re.search(r'\d{4}', mask_sensitive_digits(text)), mask_sensitive_digits(text)


@pytest.mark.parametrize('text', ['Units 70000 80000', 'Folio 9876543210', '₹9876543210', '9,87,65,432.10', 'Value 98765 NAV 43210'])
def test_amounts_and_folios_stay(text):
    from app.services.mira.picture_rows import mask_sensitive_digits
    assert mask_sensitive_digits(text) == text


@pytest.mark.parametrize('private', ['पैन ABCDE1234F', 'मोबाइल 9876543210', 'खाता संख्या 123456789012', 'PAN: ABCDE1234F'])
def test_a_private_line_never_joins_the_fund_above_it(private):
    table = rows_to_table([_line('Fund', 10, 10), _line('Value', 300, 10), _line('Alpha Flexi Cap Fund', 10, 50), _line('₹10,000', 300, 50),
                           _line(private, 10, 75)])
    assert [r['fund'] for r in table.rows] == ['Alpha Flexi Cap Fund']


def test_a_bullet_after_the_name_keeps_the_fund():
    table = rows_to_table([_line('Fund', 10, 10), _line('Value', 300, 10), _line('Alpha Flexi Cap Fund •', 10, 50), _line('₹10,000', 300, 50)])
    assert table.rows[0]['fund'].startswith('Alpha Flexi Cap Fund')


def test_comparing_for_a_child_is_refused(portfolio_world):
    db, user, _, _ = portfolio_world
    child = HouseholdMember(user_id=user.id, name='Invented Child', relationship=Relationship.CHILD, created_at=datetime.now(timezone.utc))
    db.add(child)
    db.flush()
    ctx = SkillContext(db=db, user=user, member_ids=[child.id], member_label='', today=date(2026, 12, 29), language='en')
    with pytest.raises(MiraError):
        explain_gap(ctx, [Line('Alpha Flexi Cap Fund', Decimal('10000'), Decimal('100'))])
