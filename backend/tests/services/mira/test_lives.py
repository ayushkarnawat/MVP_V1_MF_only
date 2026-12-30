import time
from datetime import date, datetime, timezone
from decimal import Decimal

from app.models.enums import ImportStatus, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.mira.lives import Months, monthly_returns, one_life, run_lives, seed_for, setup_lives
from app.services.mira.schemas import Goal, LivesIn


def _flat_months(n: int = 48, r: float = 0.0) -> Months:
    return Months(values=tuple([r] * n), months_of_history=n)


def _varied_months() -> Months:
    cycle = [0.02, -0.03, 0.015, 0.04, -0.05, 0.01, 0.025, -0.01, 0.03, -0.02, 0.005, 0.018]
    return Months(values=tuple(cycle * 5), months_of_history=60)


def _sample_goals() -> list[Goal]:
    return [
        Goal(id='g-college', kind='college', name='College', amount_today='1200000',
             target_date='2031-12-31', movable=False, on=True),
        Goal(id='g-home', kind='home', name='House', amount_today='2000000',
             target_date='2030-12-31', movable=True, on=True),
        Goal(id='g-car', kind='car', name='Car', amount_today='600000',
             target_date='2029-12-31', movable=True, on=True),
        Goal(id='g-trip', kind='trip', name='Trip', amount_today='400000',
             target_date='2028-12-31', movable=True, on=True),
    ]


def test_flat_returns_match_the_plain_sum():
    months = _flat_months(48, 0.0)
    body = LivesIn(mode='save', goal_ids=['g1'], pot='100000', monthly='10000',
                   amount='460000', years=3, member_id=None)
    out = run_lives(body, months, seed=12345, today=date(2026, 12, 30))
    assert out.reached == 1000
    assert out.missing is None
    # pot (100,000) + 36 * 10,000 = 460,000
    one = one_life(body, months, seed=12345, life=0, today=date(2026, 12, 30))
    assert Decimal(one.points[-1].y) == Decimal('460000.0')


def test_same_question_same_lives():
    months = _varied_months()
    body = LivesIn(mode='save', goal_ids=['g1'], pot='500000', monthly='15000',
                   amount='1500000', years=4, member_id=None)
    seed = seed_for('user-1', 'save', ['g1'])
    first = run_lives(body, months, seed, today=date(2026, 12, 30))
    second = run_lives(body, months, seed, today=date(2026, 12, 30))
    assert first.reached == second.reached
    assert [c.life_ids for c in first.columns] == [c.life_ids for c in second.columns]


def test_lives_add_up_to_1000():
    months = _varied_months()
    body = LivesIn(mode='save', goal_ids=['g1'], pot='500000', monthly='15000',
                   amount='1500000', years=4, member_id=None)
    out = run_lives(body, months, seed=42, today=date(2026, 12, 30))
    assert len(out.columns) == 44
    all_ids = [lid for col in out.columns for lid in col.life_ids]
    assert len(all_ids) == 1000
    assert sorted(all_ids) == list(range(1000))


def test_one_life_ends_where_its_dot_stands():
    months = _varied_months()
    body = LivesIn(mode='save', goal_ids=['g1'], pot='500000', monthly='15000',
                   amount='1500000', years=4, member_id=None)
    seed = seed_for('user-2', 'save', ['g1'])
    out = run_lives(body, months, seed, today=date(2026, 12, 30))
    for col in out.columns:
        if col.life_ids:
            lid = col.life_ids[0]
            one = one_life(body, months, seed, lid, today=date(2026, 12, 30))
            assert one.reached == col.ok
            end_val = float(one.points[-1].y)
            if col.ok:
                assert end_val >= 1500000
            else:
                assert end_val < 1500000
            break


def test_later_goal_costs_more():
    months = _flat_months(60, 0.0)
    goals = [
        Goal(id='g-home', kind='home', name='House', amount_today='1000000',
             target_date='2029-12-31', movable=True, on=True),
    ]
    base = LivesIn(mode='all', goal_ids=['g-home'], pot='0', monthly='0', moves={}, member_id=None)
    moved = LivesIn(mode='all', goal_ids=['g-home'], pot='0', monthly='0', moves={'g-home': 1}, member_id=None)
    out_base = run_lives(base, months, seed=7, goals=goals, today=date(2026, 12, 30))
    out_moved = run_lives(moved, months, seed=7, goals=goals, today=date(2026, 12, 30))
    assert out_base.per_goal[0].name != out_moved.per_goal[0].name


def test_college_is_never_suggested_to_move():
    months = _varied_months()
    goals = [
        Goal(id='g-college', kind='college', name='College', amount_today='3000000',
             target_date='2028-12-31', movable=False, on=True),
    ]
    body = LivesIn(mode='all', goal_ids=['g-college'], pot='100000', monthly='5000', member_id=None)
    out = run_lives(body, months, seed=9, goals=goals, today=date(2026, 12, 30))
    assert out.per_goal[0].movable is False
    assert out.per_goal[0].can_later is False
    assert out.per_goal[0].can_sooner is False
    if out.try_that is not None:
        assert out.try_that.move != 'g-college'


def test_together_never_beats_alone():
    months = _varied_months()
    goals = _sample_goals()
    body = LivesIn(mode='all', goal_ids=[g.id for g in goals], pot='1000000', monthly='25000', member_id=None)
    out = run_lives(body, months, seed=11, goals=goals, today=date(2026, 12, 30))
    for pg in out.per_goal:
        assert pg.together <= pg.alone


def test_spending_that_runs_out_gives_the_year():
    months = _flat_months(48, 0.0)
    body = LivesIn(mode='spend', goal_ids=['retire'], pot='120000', monthly='0',
                   spend_monthly='25000', years=10, member_id=None)
    out = run_lives(body, months, seed=13, today=date(2026, 12, 30))
    assert out.reached == 0
    one = one_life(body, months, seed=13, life=0, today=date(2026, 12, 30))
    assert one.reached is False
    assert '2027' in one.sentence


def test_new_user_gets_missing_not_lives(db_session):
    user = User(phone_number='+919000000061', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    setup = setup_lives(db_session, user, today=date(2026, 12, 30))
    assert setup.missing is not None
    assert setup.missing.type == 'missing'

    months = monthly_returns(db_session, [], date(2026, 12, 30))
    assert months.months_of_history == 0
    out = run_lives(LivesIn(mode='save', goal_ids=['x'], pot='0', monthly='0', amount='500000', years=3, member_id=None),
                    months, seed=1, today=date(2026, 12, 30))
    assert out.missing is not None
    assert out.columns == []


def test_words_never_promise():
    months = _varied_months()
    goals = _sample_goals()
    for mode, gids in [('save', ['g-home']), ('spend', ['retire']), ('all', [g.id for g in goals])]:
        body = LivesIn(mode=mode, goal_ids=gids, pot='1000000', monthly='20000',
                       amount='2000000', spend_monthly='50000', years=5, member_id=None)
        out = run_lives(body, months, seed=21, goals=goals, today=date(2026, 12, 30))
        one = one_life(body, months, seed=21, life=0, goals=goals, today=date(2026, 12, 30))
        for text in [out.sentence, out.help or '', out.note or '', one.sentence, one.tail or '']:
            assert 'you will have' not in text.casefold()


def test_under_two_seconds_for_all_goals():
    months = Months(values=tuple([0.008, -0.005, 0.012, -0.01] * 30), months_of_history=120)
    goals = _sample_goals()
    body = LivesIn(mode='all', goal_ids=[g.id for g in goals], pot='1200000', monthly='25000', member_id=None)
    # Warm-up run
    run_lives(body, months, seed=99, goals=goals, today=date(2026, 12, 30))

    start = time.perf_counter()
    out = run_lives(body, months, seed=99, goals=goals, today=date(2026, 12, 30))
    elapsed = time.perf_counter() - start
    assert elapsed < 2.0
    assert out.total == 1000


def test_child_holdings_excluded_and_young_fund_filled(db_session):
    user = User(phone_number='+919000000062', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    adult = HouseholdMember(user_id=user.id, name='Adult', relationship=Relationship.SELF, created_at=datetime.now(timezone.utc))
    child = HouseholdMember(user_id=user.id, name='Kid', relationship=Relationship.CHILD, created_at=datetime.now(timezone.utc))
    young_scheme = Scheme(name='Young Flexi Fund', amc_name='AMC', sebi_category='Flexi Cap')
    peer_scheme = Scheme(name='Old Flexi Peer', amc_name='AMC', sebi_category='Flexi Cap')
    db_session.add_all([adult, child, young_scheme, peer_scheme])
    db_session.flush()

    imp = Import(household_member_id=adult.id, status=ImportStatus.IMPORT_SUCCESSFUL, uploaded_at=datetime.now(timezone.utc))
    f_adult = Folio(household_member_id=adult.id, scheme_id=young_scheme.id, folio_number='A-1')
    f_child = Folio(household_member_id=child.id, scheme_id=peer_scheme.id, folio_number='C-1')
    db_session.add_all([imp, f_adult, f_child])
    db_session.flush()

    db_session.add(Transaction(folio_id=f_adult.id, import_id=imp.id, type=TransactionType.PURCHASE,
                               date=date(2026, 1, 1), amount=Decimal('100000'), units=Decimal('1000'), nav=Decimal('100')))
    db_session.add(Transaction(folio_id=f_child.id, import_id=imp.id, type=TransactionType.PURCHASE,
                               date=date(2026, 1, 1), amount=Decimal('900000'), units=Decimal('9000'), nav=Decimal('100')))

    # Peer has 40 months; young_scheme has only 6 months
    for i in range(40):
        yr = 2023 + (i // 12)
        mo = (i % 12) + 1
        db_session.add(NavHistory(scheme_id=peer_scheme.id, date=date(yr, mo, 28), nav=Decimal('100') + Decimal(i)))
        if i >= 34:
            db_session.add(NavHistory(scheme_id=young_scheme.id, date=date(yr, mo, 28), nav=Decimal('100') + Decimal(i - 34)))
    db_session.flush()

    months = monthly_returns(db_session, [adult.id, child.id], date(2026, 12, 30))
    # Only adult's 1000 units * latest nav (105) = 105,000; child's 900k is excluded
    assert months.pot == Decimal('105000.00')
    assert months.months_of_history >= 36
    assert len(months.filled_from) == 1
    assert months.filled_from[0].scheme_name == 'Young Flexi Fund'
