import logging
from datetime import datetime, timedelta, timezone

from uuid import UUID

import pytest
from sqlalchemy import select

from app.models.enums import Relationship
from app.models.mira import MiraFeedback, MiraMemory, MiraReceipt, MiraThread, MiraTurn
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import encrypt_bytes
from app.services.mira.dates import IST
from app.services.mira.errors import MiraError
from app.services.mira.memory import (
    confirm_memory,
    confirmed_memory_texts,
    create_memory,
    delete_memory,
    list_memories,
    offer_memory,
    person_aliases,
    update_memory,
)
from app.services.mira.status import load_status, set_preferences
from app.services.mira.threads import create_thread, delete_thread, list_threads


def _make_user(db, phone='+919000000101'):
    user = User(phone_number=phone, created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    return user


class _SessionBox:
    def __init__(self, db):
        self._db = db

    def __enter__(self):
        return self._db

    def __exit__(self, *args):
        return False

    def commit(self):
        self._db.flush()


def test_chats_off_by_default_and_gone_after_24_hours(db_session):
    from app.services.mira.nightly import run_nightly

    user = _make_user(db_session)
    assert load_status(db_session, user).saved_chats_days is None

    t0 = datetime(2026, 12, 28, 20, 15, tzinfo=timezone.utc)  # 01:45 in India
    thread = create_thread(db_session, user, now=t0)
    assert thread.saved is False
    assert thread.expires_at == t0 + timedelta(hours=24)

    turn = MiraTurn(
        user_id=user.id,
        thread_id=thread.id,
        question_encrypted=encrypt_bytes(b'What is my total?'),
        language='en',
        route_step='pattern',
    )
    db_session.add(turn)
    db_session.flush()
    db_session.add(MiraReceipt(turn_id=turn.id, user_id=user.id, skill_key='portfolio.total_value', skill_version=1, rule_version='1'))
    db_session.add(MiraFeedback(turn_id=turn.id, helpful=True))
    db_session.flush()

    assert list_threads(db_session, user) == []

    thread_id, turn_id = thread.id, turn.id
    # Before 24h: still present.
    run_nightly(t0 + timedelta(hours=1), session_factory=lambda: _SessionBox(db_session))
    assert db_session.get(MiraThread, thread_id) is not None

    # After 24h: thread, turn, receipt, and feedback are gone.
    res = run_nightly(t0 + timedelta(hours=24, minutes=1), session_factory=lambda: _SessionBox(db_session))
    assert res['counts']['unsaved_threads'] == 1
    assert db_session.get(MiraThread, thread_id) is None
    assert db_session.scalar(select(MiraTurn).where(MiraTurn.thread_id == thread_id)) is None
    assert db_session.scalar(select(MiraReceipt).where(MiraReceipt.turn_id == turn_id)) is None
    assert db_session.scalar(select(MiraFeedback).where(MiraFeedback.turn_id == turn_id)) is None


def test_saved_for_30_90_or_365_days(db_session):
    from app.services.mira.nightly import run_nightly

    user = _make_user(db_session, '+919000000102')
    set_preferences(db_session, user, saved_chats_days=30)
    t0 = datetime(2026, 10, 31, 20, 15, tzinfo=timezone.utc)  # 01:45 in India
    thread = create_thread(db_session, user, now=t0)
    db_session.add(MiraTurn(
        user_id=user.id,
        thread_id=thread.id,
        question_encrypted=encrypt_bytes(b'PAN ABCDE1234F total value ' + b'x' * 60),
        language='en',
        route_step='pattern',
    ))
    db_session.flush()

    listed = list_threads(db_session, user)
    assert len(listed) == 1
    assert 'ABCDE1234F' not in listed[0].title
    assert len(listed[0].title) <= 60

    thread_id = thread.id
    # At 29 days: kept.
    run_nightly(t0 + timedelta(days=29), session_factory=lambda: _SessionBox(db_session))
    assert db_session.get(MiraThread, thread_id) is not None

    # At 31 days: deleted.
    res = run_nightly(t0 + timedelta(days=31), session_factory=lambda: _SessionBox(db_session))
    assert res['counts']['saved_threads'] == 1
    assert db_session.get(MiraThread, thread_id) is None


def test_delete_thread_cascades(db_session):
    user = _make_user(db_session, '+919000000103')
    set_preferences(db_session, user, saved_chats_days=90)
    thread = create_thread(db_session, user)
    turn = MiraTurn(
        user_id=user.id,
        thread_id=thread.id,
        question_encrypted=encrypt_bytes(b'How much tax?'),
        language='en',
        route_step='pattern',
    )
    db_session.add(turn)
    db_session.flush()
    db_session.add(MiraReceipt(turn_id=turn.id, user_id=user.id, skill_key='tax.gains_this_year', skill_version=1, rule_version='1'))
    db_session.add(MiraFeedback(turn_id=turn.id, helpful=False))
    db_session.flush()

    delete_thread(db_session, user, thread.id)
    assert db_session.get(MiraThread, thread.id) is None
    assert db_session.scalar(select(MiraTurn).where(MiraTurn.thread_id == thread.id)) is None
    assert db_session.scalar(select(MiraReceipt).where(MiraReceipt.turn_id == turn.id)) is None
    assert db_session.scalar(select(MiraFeedback).where(MiraFeedback.turn_id == turn.id)) is None


def test_nothing_is_remembered_without_a_tap(db_session):
    user = _make_user(db_session, '+919000000104')
    set_preferences(db_session, user, remember_facts=False)
    assert offer_memory('Papa is Suresh', 'en', db=db_session, user=user) is None
    with pytest.raises(MiraError, match='not_enabled'):
        create_memory(db_session, user, kind='alias', text='Papa is Suresh')


def test_memory_offer_is_not_used_until_yes(db_session):
    user = _make_user(db_session, '+919000000105')
    thread = create_thread(db_session, user)
    turn = MiraTurn(
        user_id=user.id,
        thread_id=thread.id,
        question_encrypted=encrypt_bytes(b'I never want more than 20% in one fund'),
        language='en',
        route_step='pattern',
    )
    db_session.add(turn)
    db_session.flush()

    button = offer_memory('I never want more than 20% in one fund', 'en', db=db_session, user=user, turn_id=turn.id)
    assert button is not None
    assert button.do.kind == 'react' and button.do.target == 'memory' and button.do.value == 'yes'
    # Before tapping yes: not listed and not used in answers.
    assert list_memories(db_session, user) == []
    assert confirmed_memory_texts(db_session, user) == []

    # After tapping yes: confirmed and used.
    confirm_memory(db_session, user, button.do.id)
    items = list_memories(db_session, user)
    assert len(items) == 1
    assert items[0].kind == 'limit'
    assert 'I never want' in items[0].text
    assert 'never want' not in items[0].source
    assert confirmed_memory_texts(db_session, user) == [('limit', 'I never want more than 20% in one fund')]

    # Normal question does not trigger an offer.
    assert offer_memory('What is my portfolio worth?', 'en', db=db_session, user=user) is None


def test_memory_text_never_goes_to_a_log(db_session, caplog):
    user = _make_user(db_session, '+919000000106')
    secret = 'Secret alias Papa is Suresh XYZ987'
    with caplog.at_level(logging.DEBUG):
        item = create_memory(db_session, user, kind='alias', text=secret)
        update_memory(db_session, user, item.id, text='Updated secret alias Mummy is Sunita')
        delete_memory(db_session, user, item.id)
    assert secret not in caplog.text
    assert 'Sunita' not in caplog.text


def test_delete_memory_changes_the_next_answer(db_session):
    user = _make_user(db_session, '+919000000107')
    item = create_memory(db_session, user, kind='limit', text='No fund above 20%')
    assert confirmed_memory_texts(db_session, user) == [('limit', 'No fund above 20%')]
    delete_memory(db_session, user, item.id)
    assert confirmed_memory_texts(db_session, user) == []
    assert list_memories(db_session, user) == []


def test_person_aliases(db_session):
    user = _make_user(db_session, '+919000000108')
    now = datetime.now(timezone.utc)
    meera = HouseholdMember(user_id=user.id, name='Meera', relationship=Relationship.SPOUSE, created_at=now)
    suresh = HouseholdMember(user_id=user.id, name='Suresh', relationship=Relationship.PARENT, created_at=now)
    amit1 = HouseholdMember(user_id=user.id, name='Amit', relationship=Relationship.OTHER, relationship_other_label='Cousin', created_at=now)
    amit2 = HouseholdMember(user_id=user.id, name='Amit', relationship=Relationship.OTHER, relationship_other_label='Friend', created_at=now)
    db_session.add_all([meera, suresh, amit1, amit2])
    db_session.flush()

    create_memory(db_session, user, kind='alias', text='Mummy is Meera')
    create_memory(db_session, user, kind='alias', text='Papa Suresh hai')
    create_memory(db_session, user, kind='alias', text='चाचा Suresh हैं')
    create_memory(db_session, user, kind='alias', text='Bhai is Amit')
    create_memory(db_session, user, kind='alias', text='Sister is Unknown')

    assert person_aliases(db_session, user) == {
        'mummy': meera.id,
        'papa': suresh.id,
        'चाचा': suresh.id,
    }


@pytest.mark.parametrize('text,word', [
    ('Wife is Priya', 'wife'), ('My wife is Priya', 'wife'), ('Papa ka naam Priya hai', 'papa'), ('मम्मी का नाम Priya Sharma है', 'मम्मी'),
    ('call my mother Priya', 'mother'), ('meri behen Priya hai', 'behen'), ("My sister's name is Priya", 'sister'),
])
def test_an_alias_that_is_offered_also_works(db_session, text, word):
    user = _make_user(db_session, '+919000000109')
    priya = HouseholdMember(user_id=user.id, name='Priya Sharma', relationship=Relationship.SPOUSE, created_at=datetime.now(timezone.utc))
    db_session.add(priya)
    db_session.flush()
    create_memory(db_session, user, kind='alias', text=text)
    assert person_aliases(db_session, user) == {word: priya.id}


def test_memory_offer_requires_turn_id_and_expires_after_24h(db_session):
    from app.services.mira.nightly import run_nightly

    user = _make_user(db_session, '+919000000109')
    with pytest.raises(MiraError, match='failed'):
        offer_memory('Papa is Suresh', 'en', db=db_session, user=user, turn_id=None)

    t0 = datetime(2026, 12, 29, 20, 0, tzinfo=IST)
    thread = create_thread(db_session, user, now=t0)
    turn = MiraTurn(
        user_id=user.id,
        thread_id=thread.id,
        question_encrypted=encrypt_bytes(b'Papa is Suresh'),
        language='en',
        route_step='pattern',
        created_at=t0.astimezone(timezone.utc),
    )
    db_session.add(turn)
    db_session.flush()

    button = offer_memory('Papa is Suresh', 'en', db=db_session, user=user, turn_id=turn.id)
    offer_id = UUID(button.do.id)

    # Next night (6 hours later): still kept.
    run_nightly(datetime(2026, 12, 30, 1, 45, tzinfo=IST), session_factory=lambda: _SessionBox(db_session))
    assert db_session.get(MiraMemory, offer_id) is not None

    # After 24 hours: deleted.
    run_nightly(datetime(2026, 12, 31, 1, 45, tzinfo=IST), session_factory=lambda: _SessionBox(db_session))
    assert db_session.get(MiraMemory, offer_id) is None
