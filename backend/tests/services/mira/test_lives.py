import time
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.enums import ImportStatus, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraGoalProfile
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.mira.errors import MiraError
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
    goals = _sample_goals()
    cases = [
        ('save', LivesIn(mode='save', goal_ids=['g-home'], pot='500000', monthly='15000',
                         amount='1500000', years=4, member_id=None)),
        ('spend', LivesIn(mode='spend', goal_ids=['retire'], pot='10000000', monthly='0',
                          spend_monthly='60000', years=25, member_id=None)),
        ('all', LivesIn(mode='all', goal_ids=[g.id for g in goals], pot='1000000', monthly='25000',
                        member_id=None)),
    ]
    for mode, body in cases:
        seed = seed_for('user-2', mode, body.goal_ids)
        out = run_lives(body, months, seed, goals=goals, today=date(2026, 12, 30))
        # Green dots must add up to reached in every mode, with no mixed columns.
        green_dots = sum(len(col.life_ids) for col in out.columns if col.ok)
        assert green_dots == out.reached

        all_ids = [(col.ok, lid) for col in out.columns for lid in col.life_ids]
        assert len(all_ids) == 1000
        # Sample 100 lives evenly across the sorted columns in each mode.
        step = max(1, len(all_ids) // 100)
        sampled = all_ids[::step][:100]
        assert len(sampled) == 100
        for col_ok, lid in sampled:
            one = one_life(body, months, seed, lid, goals=goals, today=date(2026, 12, 30))
            assert one.reached == col_ok
            if mode == 'save':
                end_val = float(one.points[-1].y)
                assert (end_val >= 1500000) is col_ok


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


def test_draws_do_not_depend_on_years_or_ticked_goals():
    months = _varied_months()
    assert seed_for('user-9', 'all', ['g1', 'g2']) == seed_for('user-9', 'all', ['g1'])
    seed = seed_for('user-9', 'save', ['g1'])
    short_b = LivesIn(mode='save', goal_ids=['g1'], pot='100000', monthly='10000', amount='500000', years=2, member_id=None)
    long_b = LivesIn(mode='save', goal_ids=['g1'], pot='100000', monthly='10000', amount='500000', years=5, member_id=None)
    one_short = one_life(short_b, months, seed, 42, today=date(2026, 12, 30))
    one_long = one_life(long_b, months, seed, 42, today=date(2026, 12, 30))
    assert one_short.points[0].y == one_long.points[0].y
    # Month 24 (x='24') must match identically between 2-year and 5-year horizons for the same life.
    p24_short = next(p.y for p in one_short.points if p.x == '24')
    p24_long = next(p.y for p in one_long.points if p.x == '24')
    assert p24_short == p24_long


def test_real_months_for_saved_date_and_whole_years_when_moved():
    months = _flat_months(48, 0.0)
    today = date(2026, 12, 30)
    goal = Goal(id='g-3m', kind='trip', name='Trip', amount_today='130000',
                target_date='2027-03-30', movable=True, on=True)
    # Setup sends years=1 for a 3-month goal; keeping years=1 uses real 3 months and names 30 March 2027.
    unmoved = LivesIn(mode='save', goal_ids=['g-3m'], pot='100000', monthly='10000',
                      amount='130000', years=1, member_id=None)
    out = run_lives(unmoved, months, seed=1, goals=[goal], today=today)
    assert out.reached == 1000
    assert '30 March 2027' in out.sentence
    one = one_life(unmoved, months, seed=1, life=0, goals=[goal], today=today)
    assert Decimal(one.points[-1].y) == Decimal('130000.0')

    # Moving the slider to years=2 counts 24 whole months.
    moved = LivesIn(mode='save', goal_ids=['g-3m'], pot='100000', monthly='10000',
                    amount='340000', years=2, member_id=None)
    one_moved = one_life(moved, months, seed=1, life=0, goals=[goal], today=today)
    assert Decimal(one_moved.points[-1].y) == Decimal('340000.0')


def test_no_cut_at_10_years_for_saved_date(db_session):
    user = User(phone_number='+919000000063', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    g = MiraGoalProfile(user_id=user.id, goal='home', name='Long House',
                        amount=Decimal('2000000'), target_date=date(2041, 12, 31), movable=True, included=True)
    db_session.add(g)
    db_session.flush()

    setup = setup_lives(db_session, user, today=date(2026, 12, 30))
    years_slider = next(s for s in setup.goals[0].sliders if s.key == 'years')
    assert int(years_slider.max) >= 15
    assert years_slider.value == '15'

    months = _flat_months(48, 0.0)
    goal = Goal(id=str(g.id), kind='home', name='Long House', amount_today='2000000',
                target_date='2041-12-31', movable=True, on=True)
    out = run_lives(LivesIn(mode='all', goal_ids=[str(g.id)], pot='0', monthly='0', member_id=None),
                    months, seed=1, goals=[goal], today=date(2026, 12, 30))
    assert out.per_goal[0].when == '15 years'


def test_all_together_excludes_retirement_and_incomplete_goals():
    months = _varied_months()
    goals = [
        Goal(id='g-ret', kind='retirement', name='Retirement', amount_today='10000000',
             target_date='2040-12-31', movable=False, on=True),
        Goal(id='g-inc', kind='car', name='Car', amount_today=None,
             target_date='2029-12-31', movable=True, on=True),
        Goal(id='g-home', kind='home', name='House', amount_today='2000000',
             target_date='2030-12-31', movable=True, on=True),
        Goal(id='g-trip', kind='trip', name='Trip', amount_today='400000',
             target_date='2028-12-31', movable=True, on=True),
    ]
    out = run_lives(LivesIn(mode='all', goal_ids=['g-home', 'g-trip'], pot='1000000', monthly='25000', member_id=None),
                    months, seed=5, goals=goals, today=date(2026, 12, 30))
    assert [pg.goal_id for pg in out.per_goal] == ['g-trip', 'g-home']


def test_columns_and_life_ids_ordered_worst_to_best():
    months = _varied_months()
    body = LivesIn(mode='save', goal_ids=['g1'], pot='500000', monthly='15000',
                   amount='1500000', years=4, member_id=None)
    seed = seed_for('user-order', 'save', ['g1'])
    out = run_lives(body, months, seed, today=date(2026, 12, 30))
    assert out.columns[0].from_ == '₹0'
    assert out.columns[-1].to == 'Lots left over'
    flat_ids = [lid for col in out.columns for lid in col.life_ids]
    end_vals = [float(one_life(body, months, seed, lid, today=date(2026, 12, 30)).points[-1].y) for lid in flat_ids[::20]]
    assert end_vals == sorted(end_vals)
    # Places 50, 500, 950 are ordered from unlucky to middling to lucky in every mode.
    goals = _sample_goals()
    for mode, m_body in [
        ('spend', LivesIn(mode='spend', goal_ids=['retire'], pot='10000000', monthly='0',
                          spend_monthly='60000', years=25, member_id=None)),
        ('all', LivesIn(mode='all', goal_ids=[g.id for g in goals], pot='1000000', monthly='25000', member_id=None)),
    ]:
        m_seed = seed_for('user-order', mode, m_body.goal_ids)
        m_out = run_lives(m_body, months, m_seed, goals=goals, today=date(2026, 12, 30))
        m_ids = [lid for col in m_out.columns for lid in col.life_ids]
        assert len(m_ids) == 1000
        p50 = one_life(m_body, months, m_seed, m_ids[50], goals=goals, today=date(2026, 12, 30))
        p500 = one_life(m_body, months, m_seed, m_ids[500], goals=goals, today=date(2026, 12, 30))
        p950 = one_life(m_body, months, m_seed, m_ids[950], goals=goals, today=date(2026, 12, 30))
        assert (not p50.reached) or p500.reached
        assert (not p500.reached) or p950.reached


def test_invalid_lives_inputs_and_missing_one_life_raise():
    months_ok = _varied_months()
    months_short = _flat_months(24, 0.0)
    with pytest.raises(MiraError, match='not_found'):
        one_life(LivesIn(mode='save', goal_ids=['g1'], pot='0', monthly='0', amount='100000', years=3, member_id=None),
                 months_short, seed=1, life=0)
    for bad in [
        LivesIn(mode='save', goal_ids=['g1'], pot='-1', monthly='0', amount='100000', years=3, member_id=None),
        LivesIn(mode='save', goal_ids=['g1'], pot='abc', monthly='0', amount='100000', years=3, member_id=None),
        LivesIn(mode='save', goal_ids=['g1'], pot='0', monthly='0', amount='-5', years=3, member_id=None),
        LivesIn(mode='save', goal_ids=['g1'], pot='0', monthly='0', amount='bad', years=3, member_id=None),
        LivesIn(mode='spend', goal_ids=['retire'], pot='1000000', monthly='0', spend_monthly='-100', years=25, member_id=None),
        LivesIn(mode='spend', goal_ids=['retire'], pot='1000000', monthly='0', spend_monthly='NaN', years=25, member_id=None),
        LivesIn(mode='save', goal_ids=['g1'], pot='0', monthly='0', amount='100000', years=0, member_id=None),
        LivesIn(mode='save', goal_ids=['g1'], pot='0', monthly='0', amount='100000', years=51, member_id=None),
        LivesIn(mode='all', goal_ids=['g1'], pot='0', monthly='0', moves={'g1': 99}, member_id=None),
    ]:
        with pytest.raises(MiraError, match='failed'):
            run_lives(bad, months_ok, seed=1)


def test_monthly_returns_excludes_present_month_and_requires_80_percent(db_session):
    user = User(phone_number='+919000000064', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    adult = HouseholdMember(user_id=user.id, name='Adult', relationship=Relationship.SELF, created_at=datetime.now(timezone.utc))
    s_big = Scheme(name='Big Fund', amc_name='AMC', sebi_category='Large Cap')
    s_small = Scheme(name='Small Fund', amc_name='AMC', sebi_category='Large Cap')
    db_session.add_all([adult, s_big, s_small])
    db_session.flush()

    imp = Import(household_member_id=adult.id, status=ImportStatus.IMPORT_SUCCESSFUL, uploaded_at=datetime.now(timezone.utc))
    f_big = Folio(household_member_id=adult.id, scheme_id=s_big.id, folio_number='B-1')
    f_small = Folio(household_member_id=adult.id, scheme_id=s_small.id, folio_number='S-1')
    db_session.add_all([imp, f_big, f_small])
    db_session.flush()

    db_session.add(Transaction(folio_id=f_big.id, import_id=imp.id, type=TransactionType.PURCHASE,
                               date=date(2020, 1, 1), amount=Decimal('90000'), units=Decimal('900'), nav=Decimal('100')))
    db_session.add(Transaction(folio_id=f_small.id, import_id=imp.id, type=TransactionType.PURCHASE,
                               date=date(2020, 1, 1), amount=Decimal('10000'), units=Decimal('100'), nav=Decimal('100')))

    # Small fund has 42 months; big fund only has 38 months (so first 4 months have < 80% coverage).
    # Also add a NAV in today's unfinished month (2026-12-15) which must be ignored.
    for i in range(43):
        yr = 2023 + (i // 12)
        mo = (i % 12) + 1
        dt = date(yr, mo, 28)
        db_session.add(NavHistory(scheme_id=s_small.id, date=dt, nav=Decimal('100') + Decimal(i)))
        if i >= 4:
            db_session.add(NavHistory(scheme_id=s_big.id, date=dt, nav=Decimal('100') + Decimal(i)))
    db_session.add(NavHistory(scheme_id=s_big.id, date=date(2026, 12, 15), nav=Decimal('999')))
    db_session.add(NavHistory(scheme_id=s_small.id, date=date(2026, 12, 15), nav=Decimal('999')))
    db_session.flush()

    months = monthly_returns(db_session, [adult.id], date(2026, 12, 30))
    # Big fund has 39 month-end prices before 2026-12, so 38 monthly returns (months after the <80% gap).
    assert months.months_of_history == 38


def test_young_fund_borrows_from_at_most_30_same_category_peers_deterministically(db_session):
    user = User(phone_number='+919000000065', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    adult = HouseholdMember(user_id=user.id, name='Adult', relationship=Relationship.SELF, created_at=datetime.now(timezone.utc))
    young = Scheme(name='Young Midcap', amc_name='AMC', sebi_category='Mid Cap')
    other_cat = Scheme(name='Old Smallcap', amc_name='AMC', sebi_category='Small Cap')
    recent_peer = Scheme(name='Recent Midcap', amc_name='AMC', sebi_category='Mid Cap')
    peers = [Scheme(name=f'Peer Midcap {i:02d}', amc_name='AMC', sebi_category='Mid Cap') for i in range(32)]
    db_session.add_all([adult, young, other_cat, recent_peer, *peers])
    db_session.flush()

    imp = Import(household_member_id=adult.id, status=ImportStatus.IMPORT_SUCCESSFUL, uploaded_at=datetime.now(timezone.utc))
    folio = Folio(household_member_id=adult.id, scheme_id=young.id, folio_number='M-1')
    db_session.add_all([imp, folio])
    db_session.flush()
    db_session.add(Transaction(folio_id=folio.id, import_id=imp.id, type=TransactionType.PURCHASE,
                               date=date(2026, 1, 1), amount=Decimal('100000'), units=Decimal('1000'), nav=Decimal('100')))

    # Young fund has 6 months (2026-06..2026-11); peers have 40 months; other_cat and recent_peer must be ignored.
    for i in range(40):
        yr = 2023 + ((i + 7) // 12)
        mo = ((i + 7) % 12) + 1
        dt = date(yr, mo, 28)
        db_session.add(NavHistory(scheme_id=other_cat.id, date=dt, nav=Decimal('100') + Decimal(i * 3)))
        for p in peers:
            db_session.add(NavHistory(scheme_id=p.id, date=dt, nav=Decimal('100') + Decimal(i)))
        if i >= 34:
            db_session.add(NavHistory(scheme_id=young.id, date=dt, nav=Decimal('100') + Decimal(i - 34)))
        if i >= 35:
            db_session.add(NavHistory(scheme_id=recent_peer.id, date=dt, nav=Decimal('200') + Decimal(i)))
    db_session.flush()

    m1 = monthly_returns(db_session, [adult.id], date(2026, 12, 30))
    m2 = monthly_returns(db_session, [adult.id], date(2026, 12, 30))
    assert m1.months_of_history >= 36
    assert m1.values == m2.values
    seed = seed_for(user.id, 'save', ['g1'])
    body = LivesIn(mode='save', goal_ids=['g1'], pot='100000', monthly='10000', amount='500000', years=3, member_id=None)
    o1 = run_lives(body, m1, seed, today=date(2026, 12, 30))
    o2 = run_lives(body, m2, seed, today=date(2026, 12, 30))
    assert [c.life_ids for c in o1.columns] == [c.life_ids for c in o2.columns]


def test_what_helps_most_names_the_number_the_button_gives():
    today = date(2026, 12, 31)
    goals = [Goal(id='g-home', kind='home', name='House', amount_today='1300000', target_date='2029-05-31', movable=True, on=True)]
    body = LivesIn(mode='all', goal_ids=['g-home'], pot='680000', monthly='20000', member_id=None)
    first = run_lives(body, _varied_months(), 7, goals=goals, today=today)
    assert first.try_that is not None
    change = {'moves': {first.try_that.move: 1}} if first.try_that.move else {'monthly': first.try_that.monthly}
    pressed = run_lives(body.model_copy(update=change), _varied_months(), 7, goals=goals, today=today)
    assert str(pressed.reached) in first.help


def test_years_are_calendar_years_and_falls_have_a_percent():
    today = date(2027, 1, 15)
    body = LivesIn(mode='spend', goal_ids=[], pot='120000', monthly='0', spend_monthly='25000', years=10, member_id=None)
    one = one_life(body, _flat_months(), 1, 0, today=today)
    assert one.big == '2027' and 'never fell' in one.tail
    fell = one_life(body.model_copy(update={'pot': '99999999'}), _varied_months(), 1, 0, today=today)
    assert '%' in fell.tail


def test_dates_beyond_the_fifty_years_and_huge_amounts_are_refused():
    body = LivesIn(mode='save', goal_ids=['g'], pot='1', monthly='1', amount='1', target_date='2090-12-31', member_id=None)
    with pytest.raises(MiraError, match='failed'):
        run_lives(body, _flat_months(), 1, today=date(2027, 1, 5))
    for field in ('pot', 'monthly', 'amount'):
        with pytest.raises(MiraError, match='failed'):
            run_lives(body.model_copy(update={'target_date': '2030-12-31', field: '1e30'}), _flat_months(), 1)


def test_one_cost_for_a_goal_everywhere(db_session, monkeypatch):
    from app.services.mira import goals as goals_mod
    from app.services.mira.goals import read_goal, save_goals
    today = date(2026, 12, 31)
    user = User(created_at=datetime.now(timezone.utc), phone_number='+919000000877')
    db_session.add(user)
    db_session.flush()
    monkeypatch.setattr(goals_mod, 'today_ist', lambda: today)
    draft = read_goal('Car for 8 lakh by November 2027', today)
    save_goals(db_session, user, [Goal(id='new-1', kind='car', name='Car', amount_today='800000', target_date=draft.target_date, movable=True, on=True)])
    setup = setup_lives(db_session, user, today=today)
    slider = next(s for s in setup.goals[0].sliders if s.key == 'amount')
    card = goals_mod.cost_by_then(Decimal('800000'), goals_mod.years_until(date(2027, 11, 30), today))
    assert abs(Decimal(slider.value) - card) < 1


def test_a_saved_date_that_has_passed_is_asked_again(db_session):
    user = User(created_at=datetime.now(timezone.utc), phone_number='+919000000878')
    db_session.add(user)
    db_session.flush()
    db_session.add(MiraGoalProfile(user_id=user.id, goal='car', name='Car', amount=Decimal('800000'), target_date=date(2025, 12, 31),
                                   movable=True, included=True, updated_at=datetime.now(timezone.utc)))
    db_session.flush()
    assert setup_lives(db_session, user, today=date(2026, 12, 31)).goals[0].ask is not None


def test_closed_funds_do_not_take_the_place_of_a_living_peer(db_session):
    from uuid import UUID
    now = datetime.now(timezone.utc)
    user = User(created_at=datetime.now(timezone.utc), phone_number='+919000000879')
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name='Asha', relationship=Relationship.SELF, created_at=now)
    young = Scheme(name='Young Fund', amc_name='A', sebi_category='Flexi Cap', is_active=True)
    dead = [Scheme(id=UUID(int=i + 1), name=f'Dead {i}', amc_name='A', sebi_category='Flexi Cap', is_active=False) for i in range(30)]
    peer = Scheme(id=UUID(int=2 ** 100), name='Living', amc_name='A', sebi_category='Flexi Cap', is_active=True)
    db_session.add_all([member, young, peer, *dead])
    db_session.flush()
    folio = Folio(household_member_id=member.id, scheme_id=young.id, folio_number='F1', last_seen_as_of=date(2026, 12, 1))
    imported = Import(household_member_id=member.id, status=ImportStatus.IMPORT_SUCCESSFUL, uploaded_at=now)
    db_session.add_all([folio, imported])
    db_session.flush()
    db_session.add(Transaction(folio_id=folio.id, import_id=imported.id, type=TransactionType.PURCHASE, date=date(2026, 3, 1),
                               amount=Decimal('1000'), units=Decimal('100'), nav=Decimal('10')))
    db_session.add_all(NavHistory(scheme_id=d.id, date=date(2015, 1, 31), nav=Decimal('10')) for d in dead)
    for n in range(60):
        year, month = divmod(2022 * 12 + n, 12)
        db_session.add(NavHistory(scheme_id=peer.id, date=date(year, month + 1, 28), nav=Decimal(10 + n)))
        if (year, month + 1) >= (2026, 3):
            db_session.add(NavHistory(scheme_id=young.id, date=date(year, month + 1, 28), nav=Decimal(10 + n)))
    db_session.flush()
    assert monthly_returns(db_session, [member.id], date(2026, 12, 30)).months_of_history >= 36
