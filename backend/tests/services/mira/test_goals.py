from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.mira import MiraGoalProfile, MiraMemory
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import encrypt_bytes
from app.services.mira.about_me import about, forget, next_question, save_about, what_i_know
from app.services.mira.errors import MiraError
from app.services.mira.goals import cost_by_then, is_movable, list_goals, read_goal, save_goals
from app.services.mira.schemas import Goal


def _make_user(db, phone='+919000000051'):
    user = User(phone_number=phone, created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    return user


def test_europe():
    draft = read_goal('Take my parents to Europe in 2029, around 8 lakh', date(2026, 12, 30))
    assert draft.kind == 'own'
    assert draft.name == 'Take my parents to Europe'
    assert draft.amount_today == '800000'
    assert draft.target_date == '2029-12-31'
    assert draft.ask is None
    assert len(draft.rows) == 3


def test_hinglish_college_goal():
    draft = read_goal('beti ki college ke liye 20 lakh, 2032 mein', date(2026, 12, 30))
    assert draft.kind == 'college'
    assert draft.amount_today == '2000000'
    assert draft.target_date == '2032-12-31'
    assert draft.ask is None
    assert is_movable(draft.kind) is False


def test_missing_amount_is_asked_not_guessed():
    draft = read_goal('Buy a car in 2029', date(2026, 12, 30))
    assert draft.amount_today is None
    assert draft.ask is not None
    assert 'cost today' in draft.ask.text.casefold()
    completed = read_goal('10 lakh', date(2026, 12, 30), draft=draft)
    assert completed.amount_today == '1000000'
    assert completed.target_date == '2029-12-31'
    assert completed.ask is None


def test_year_in_the_past_is_asked():
    draft = read_goal('Europe trip in 2020, 8 lakh', date(2026, 12, 30))
    assert draft.target_date is None
    assert draft.ask is not None
    assert '2020' in draft.ask.text


def test_cost_by_then():
    assert cost_by_then(Decimal('800000'), 3) == Decimal('952812.80')


def test_goal_of_hidden_member_not_found(db_session):
    owner = _make_user(db_session, '+919000000052')
    stranger = _make_user(db_session, '+919000000053')
    other_member = HouseholdMember(user_id=stranger.id, name='Other Member', created_at=datetime.now(timezone.utc))
    db_session.add(other_member)
    db_session.flush()
    other_goal = MiraGoalProfile(user_id=stranger.id, member_id=other_member.id, goal='home', name='Flat', movable=True)
    db_session.add(other_goal)
    db_session.flush()

    with pytest.raises(MiraError, match='not_found'):
        list_goals(db_session, owner, member_id=str(other_member.id))

    with pytest.raises(MiraError, match='not_found'):
        save_goals(db_session, owner, [
            Goal(id=str(other_goal.id), kind='home', name='Flat', amount_today='1000000',
                 target_date='2030-12-31', movable=True, on=True),
        ])


def test_save_goals_assigns_real_id_and_enforces_movable(db_session):
    user = _make_user(db_session, '+919000000054')
    saved = save_goals(db_session, user, [
        Goal(id='new-1', kind='college', name='College', amount_today='2000000',
             target_date='2032-12-31', movable=True, on=True),
        Goal(id='new-2', kind='home', name='House', amount_today='2500000',
             target_date='2030-12-31', movable=False, on=True),
    ])
    assert len(saved) == 2
    assert not saved[0].id.startswith('new-')
    assert saved[0].movable is False
    assert saved[1].movable is True


def test_forget_deletes_the_row(db_session):
    user = _make_user(db_session, '+919000000055')
    mem = MiraMemory(user_id=user.id, kind='limit', text_encrypted=encrypt_bytes(b'Max 20% in small cap'))
    db_session.add(mem)
    db_session.flush()

    info = about(db_session, user)
    assert len(info.limits) == 1
    assert info.limits[0].text == 'Max 20% in small cap'
    assert what_i_know(db_session, user)

    forget(db_session, user, mem.id)
    assert db_session.scalar(select(MiraMemory).where(MiraMemory.id == mem.id)) is None
    with pytest.raises(MiraError, match='not_found'):
        forget(db_session, user, uuid4())


def test_skipped_question_is_not_asked_again(db_session):
    user = _make_user(db_session, '+919000000056')
    first = next_question(db_session, user)
    assert first is not None and first[0] == 'comfort'
    save_about(db_session, user, skip='comfort')

    second = next_question(db_session, user)
    assert second is not None and second[0] == 'emergency'
    save_about(db_session, user, skip='emergency')

    third = next_question(db_session, user)
    assert third is not None and third[0] == 'loans'
    save_about(db_session, user, skip='loans')

    assert next_question(db_session, user) is None


def test_list_goals_offers_without_inserting_and_empty_save_stays_empty(db_session):
    user = User(
        phone_number='+919000000057',
        primary_goals=['retirement', 'childrens_education', 'buy_home'],
        created_at=datetime.now(timezone.utc),
    )
    db_session.add(user)
    db_session.flush()

    # Even after about_me is saved, unsaved primary_goals are offered with new-<kind> ids and never inserted.
    save_about(db_session, user, comfort='calm')
    offers = list_goals(db_session, user)
    assert [g.id for g in offers] == ['new-retirement', 'new-college', 'new-home']
    rows_in_db = db_session.scalars(
        select(MiraGoalProfile).where(MiraGoalProfile.user_id == user.id, MiraGoalProfile.goal != 'about_me')
    ).all()
    assert rows_in_db == []

    # Saving an empty list writes the list_saved marker, so future reads stay empty.
    assert save_goals(db_session, user, []) == []
    assert list_goals(db_session, user) == []


def test_read_goal_multilingual_sentences():
    today = date(2026, 12, 30)
    cases = [
        # 9 English
        ('Car in 18 months, 8 lakh', 'car', '800000', '2028-06-30'),
        ('Europe trip next year, 5 lakh', 'trip', '500000', '2027-12-30'),
        ('A car for 800000 in 2029', 'car', '800000', '2029-12-31'),
        ('Buy a house for 8,00,000 in 3 years', 'home', '800000', '2029-12-30'),
        ('Wedding in 4 years, 15 lakh', 'wedding', '1500000', '2030-12-30'),
        ('Start a bakery in 2030, 12 lakh', 'business', '1200000', '2030-12-31'),
        ('College fund in 5 years, 25 lakh', 'college', '2500000', '2031-12-30'),
        ('Retirement in 2045, 2 crore', 'retirement', '20000000', '2045-12-31'),
        ('Emergency fund in 2 years, 3 lakh', 'job_loss', '300000', '2028-12-30'),
        # 9 Hindi script
        ('कार २०२९ में, 8 लाख', 'car', '800000', '2029-12-31'),
        ('बेटी की कॉलेज के लिए २०३२ में, 20 लाख', 'college', '2000000', '2032-12-31'),
        ('घर अगले साल, 25 लाख', 'home', '2500000', '2027-12-30'),
        ('शादी दो साल में, 15 लाख', 'wedding', '1500000', '2028-12-30'),
        ('यात्रा 18 महीने में, 4 लाख', 'trip', '400000', '2028-06-30'),
        ('व्यापार पाँच साल में, 10 लाख', 'business', '1000000', '2031-12-30'),
        ('रिटायरमेंट 2040 में, 1 करोड़', 'retirement', '10000000', '2040-12-31'),
        ('गाड़ी 3 साल में, 800000', 'car', '800000', '2029-12-30'),
        ('पढ़ाई ४ साल में, १० लाख', 'college', '1000000', '2030-12-30'),
        # 9 Hindi in English letters (Hinglish)
        ('car do saal mein, 8 lakh', 'car', '800000', '2028-12-30'),
        ('ghar paanch saal mein, 30 lakh', 'home', '3000000', '2031-12-30'),
        ('trip agle saal, 3 lakh', 'trip', '300000', '2027-12-30'),
        ('shaadi 18 mahine mein, 12 lakh', 'wedding', '1200000', '2028-06-30'),
        ('beti ki padhai 2032 mein, 20 lakh', 'college', '2000000', '2032-12-31'),
        ('gaadi 8,00,000, teen saal mein', 'car', '800000', '2029-12-30'),
        ('business char saal mein, 15 lakh', 'business', '1500000', '2030-12-30'),
        ('retirement 2042 mein, 2 crore', 'retirement', '20000000', '2042-12-31'),
        ('makaan 6 saal mein, 50 lakh', 'home', '5000000', '2032-12-30'),
    ]
    assert len(cases) >= 25
    for text, exp_kind, exp_amt, exp_date in cases:
        draft = read_goal(text, today)
        assert draft.kind == exp_kind, text
        assert draft.amount_today == exp_amt, text
        assert draft.target_date == exp_date, text
        assert draft.ask is None, text

    # More than 50 years ahead: ask for the date instead of accepting.
    far_year = read_goal('Retirement in 2090, 1 crore', today)
    assert far_year.target_date is None
    assert far_year.ask is not None

    far_rel = read_goal('Car in 55 years, 10 lakh', today)
    assert far_rel.target_date is None
    assert far_rel.ask is not None


def test_invalid_goal_amounts_and_dates_raise_failed(db_session):
    user = _make_user(db_session, '+919000000058')
    bad_items = [
        Goal(id='new-1', kind='car', name='Car', amount_today='-100', target_date='2030-12-31', movable=True, on=True),
        Goal(id='new-2', kind='car', name='Car', amount_today='abc', target_date='2030-12-31', movable=True, on=True),
        Goal(id='new-3', kind='car', name='Car', amount_today='NaN', target_date='2030-12-31', movable=True, on=True),
        Goal(id='new-4', kind='car', name='Car', amount_today='500000', target_date='not-a-date', movable=True, on=True),
    ]
    for item in bad_items:
        with pytest.raises(MiraError, match='failed'):
            save_goals(db_session, user, [item])


@pytest.mark.parametrize('text,amount,when,kind', [
    ('my daughter is 3 years old, save 20 lakh for her college in 15 years', '2000000', '2041-12-31', 'college'),
    ('wedding in February 2027, 15 lakh', '1500000', '2027-02-28', 'wedding'),
    ('Car by June 2028 for 6 lakh', '600000', '2028-06-30', 'car'),
    ('ghar saade teen saal mein 50 lakh', '5000000', '2030-06-30', 'home'),
    ('घर साढ़े तीन साल में 50 लाख', '5000000', '2030-06-30', 'home'),
    ('car in 2 years 6 months, 8 lakh', '800000', '2029-06-30', 'car'),
    ('कारोबार शुरू करना है 3 साल में, 12 लाख', '1200000', '2029-12-31', 'business'),
    ('I save ₹2000 per month, car for 6 lakh in 3 years', '600000', '2029-12-31', 'car'),
    ('कार के लिए 800000 रुपये 3 साल में', '800000', '2029-12-31', 'car'),
])
def test_goals_are_read_the_way_they_are_said(text, amount, when, kind):
    draft = read_goal(text, date(2026, 12, 31))
    assert (draft.amount_today, draft.target_date, draft.kind, draft.ask) == (amount, when, kind, None)


def test_two_amounts_far_dates_and_huge_amounts_are_asked():
    today = date(2027, 1, 5)
    assert read_goal('I have 2 lakh, need 10 lakh for a car in 3 years', today).amount_today is None
    assert read_goal('Car in 2077 for 8 lakh', today).target_date is None
    assert read_goal('car for 99999999999999999999999999999 in 3 years', today).amount_today is None


def test_names_are_clean():
    today = date(2026, 12, 31)
    assert read_goal('कार के लिए 800000 रुपये 3 साल में', today, language='hi').name == 'कार'
    assert 'लगभग' not in read_goal('2029 में माता-पिता को यूरोप ले जाना है, लगभग 8 लाख', today, language='hi').name


def test_saved_goals_keep_their_order_and_limits(db_session):
    user = User(created_at=datetime.now(timezone.utc), phone_number='+919000000876')
    db_session.add(user)
    db_session.flush()
    goals = [Goal(id=f'new-{i}', kind='own', name=f'G{i}', amount_today='100', target_date='2030-12-31', movable=True, on=True) for i in range(6)]
    save_goals(db_session, user, goals)
    assert [g.name for g in list_goals(db_session, user)] == [f'G{i}' for i in range(6)]
    for bad in ({'amount_today': '1e30'}, {'target_date': '2099-12-31'}):
        with pytest.raises(MiraError, match='failed'):
            save_goals(db_session, user, [goals[0].model_copy(update=bad)])


def test_offered_goals_speak_hindi(db_session, monkeypatch):
    from types import SimpleNamespace
    from app.services.mira import goals as goals_mod
    user = User(created_at=datetime.now(timezone.utc), phone_number='+919000000875', primary_goals=['buy_home'])
    db_session.add(user)
    db_session.flush()
    monkeypatch.setattr(goals_mod, 'load_status', lambda db, u: SimpleNamespace(language='hi'))
    assert [g.name for g in list_goals(db_session, user)] == ['घर']
