"""Merging two family members: Mira's tasks, goals and saved chats follow the person who stays."""
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select

from app.models import mira
from app.models.enums import MemberOrigin, Relationship
from app.models.user import HouseholdMember, User
from app.services.dashboard.member_merge import merge_member_into
from app.services.mira.jobs import engine, recipe, store

NOW = datetime(2026, 12, 30, tzinfo=timezone.utc)
TEXT = 'add 5 gram 22k gold coin for Duplicate on 3/11/2026 ₹45,000'


def family(db):
    user = User(phone_number='+919000009799', created_at=NOW)
    db.add(user)
    db.flush()
    source = HouseholdMember(user_id=user.id, name='Duplicate Person', origin=MemberOrigin.CAS_DETECTED, created_at=NOW)
    target = HouseholdMember(user_id=user.id, name='Invented Person', relationship=Relationship.PARENT, created_at=NOW)
    db.add_all([HouseholdMember(user_id=user.id, name='Me Person', relationship=Relationship.SELF, created_at=NOW), source, target])
    db.commit()
    return user, source.id, target.id


def gold_task(db, u, s):
    job = engine.start(db, u, recipe.Source(kind='gold', text=TEXT))
    if job.status != 'ready':
        job = engine.change(db, u, job.id, {'person': str(s), 'fields': {'purity_code':'22k','form':'coin','name':'Coin','acquired_on':'2026-11-03','gold_type':'physical','quantity':'5','amount_paid':'45000'}})
    assert job.status == 'ready'
    return job


def test_undo_of_a_finished_task_still_works(db_session):
    user, source, target = family(db_session)
    job = engine.confirm(db_session, user, gold_task(db_session, user, source).id)
    assert job.status == 'done'
    merge_member_into(db_session, user.id, source, target)
    assert engine.undo_job(db_session, user, job.id).status == 'undone'


def test_a_waiting_task_offers_the_person_who_stays_once(db_session):
    user, source, target = family(db_session)
    job = gold_task(db_session, user, source)
    merge_member_into(db_session, user.id, source, target)
    field = next(f for f in engine.get(db_session, user, job.id).fields if f.key == 'member_id')
    assert field.value == str(target)
    assert [o.key for o in field.options].count(str(target)) == 1 and str(source) not in {o.key for o in field.options}
    row = db_session.get(mira.MiraJob, UUID(job.id))
    assert str(source) not in str(store.unseal(row.preview_encrypted))


def test_two_own_goals_of_the_removed_person_are_both_kept(db_session):
    user, source, target = family(db_session)
    for name in ('Europe trip', 'New car'):
        db_session.add(mira.MiraGoalProfile(user_id=user.id, member_id=source, goal='own', name=name, amount=Decimal('300000')))
    db_session.commit()
    merge_member_into(db_session, user.id, source, target)
    assert {g.name for g in db_session.scalars(select(mira.MiraGoalProfile))} == {'Europe trip', 'New car'}


def test_saved_chats_and_silenced_clashes_follow(db_session):
    user, source, target = family(db_session)
    thread = mira.MiraThread(user_id=user.id, member_scope=str(source), slots={'member_id': str(source)})
    told = mira.MiraBriefing(user_id=user.id, since=NOW, until=NOW, facts_json={'clash': {'members': [str(source), 'x'], 'family_key': 'f'}})
    db_session.add_all([thread, told])
    db_session.commit()
    merge_member_into(db_session, user.id, source, target)
    db_session.expire_all()
    assert (thread.member_scope, thread.slots) == (str(target), {'member_id': str(target)})
    assert told.facts_json['clash']['members'] == [str(target), 'x']
