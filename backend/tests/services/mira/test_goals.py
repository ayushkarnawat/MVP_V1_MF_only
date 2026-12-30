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
