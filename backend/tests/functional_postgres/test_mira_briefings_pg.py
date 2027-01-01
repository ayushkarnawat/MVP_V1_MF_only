"""Run with the migrated Postgres test database, never a real website."""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
from types import SimpleNamespace as NS

import pytest
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from app.models.mira import MiraBriefing, MiraPreference
from app.models.user import HouseholdMember, User
from app.services.mira.briefing import current, holdings_mark
from app.services.import_.crypto import encrypt_bytes

pytestmark = pytest.mark.postgres


def test_two_tabs_show_one(monkeypatch):
    import socket
    monkeypatch.setattr(socket.socket, 'connect', lambda *a: pytest.fail('Network forbidden'))
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL required')
    engine = create_engine(url)
    now = datetime.now(timezone.utc)
    monkeypatch.setattr('app.services.mira.briefing.load_status', lambda *a: NS(enabled=True, consent={'mira':'given'}, popup=True, language='en'))
    with Session(engine) as db:
        user = User(phone_number='+919000000062', created_at=now);db.add(user);db.flush()
        person = HouseholdMember(user_id=user.id, name='Invented Adult', created_at=now);db.add(person);db.flush()
        db.add(MiraPreference(user_id=user.id, last_seen_at=now-timedelta(days=2)))
        row = MiraBriefing(user_id=user.id, since=now-timedelta(days=2), until=now-timedelta(hours=1),
            text_encrypted=encrypt_bytes(b'{"en":"Invented sentence","hi":"Invented sentence"}'),
            facts_json=dict(member_ids=[str(person.id)],figures={},nav_as_of=now.date().isoformat(),pending=False,
                holdings_mark=holdings_mark(db,user,[person.id])))
        db.add(row);db.commit();uid, bid=user.id,row.id
    barrier=Barrier(2)
    def open_tab():
        with Session(engine) as db:
            barrier.wait(timeout=10)
            result=current(db,db.get(User,uid),now)
            db.commit()
            return result
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(open_tab) for _ in range(2)]
            assert all(f.result(timeout=20) is not None for f in futures)
        with Session(engine) as db:
            rows=list(db.scalars(select(MiraBriefing).where(MiraBriefing.user_id==uid)))
            assert len(rows)==2 and sum(bool(r.facts_json.get('visit')) for r in rows)==1
            assert sum(r.shown_at is not None for r in rows)==1
    finally:
        with Session(engine) as db:
            db.execute(delete(MiraBriefing).where(MiraBriefing.user_id==uid))
            db.execute(delete(MiraPreference).where(MiraPreference.user_id==uid))
            db.execute(delete(HouseholdMember).where(HouseholdMember.user_id==uid))
            db.execute(delete(User).where(User.id==uid));db.commit()
        engine.dispose()


def test_two_tabs_start_first_visit_without_text(monkeypatch):
    import socket
    monkeypatch.setattr(socket.socket,'connect',lambda *a:pytest.fail('Network forbidden'))
    url=os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL required')
    engine=create_engine(url)
    now=datetime.now(timezone.utc)
    previous=now-timedelta(days=2)
    monkeypatch.setattr('app.services.mira.briefing.load_status',lambda *a:NS(enabled=True,consent={'mira':'given'},popup=True,language='en'))
    with Session(engine) as db:
        user=User(phone_number='+919000000063',created_at=now);db.add(user);db.flush()
        uid=user.id
        db.add(MiraPreference(user_id=uid,last_seen_at=previous));db.commit()
    barrier=Barrier(2)
    def open_tab():
        with Session(engine) as db:
            barrier.wait(timeout=10)
            result=current(db,db.get(User,uid),now)
            db.commit()
            return result
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(open_tab) for _ in range(2)]
            assert all(f.result(timeout=20) is None for f in futures)
        with Session(engine) as db:
            rows=list(db.scalars(select(MiraBriefing).where(MiraBriefing.user_id==uid)))
            assert len(rows)==1 and rows[0].text_encrypted is None
            assert rows[0].facts_json['visit']['since']==previous.isoformat()
            assert db.get(MiraPreference,uid).last_seen_at==now
    finally:
        with Session(engine) as db:
            db.execute(delete(MiraBriefing).where(MiraBriefing.user_id==uid))
            db.execute(delete(MiraPreference).where(MiraPreference.user_id==uid))
            db.execute(delete(User).where(User.id==uid));db.commit()
        engine.dispose()


@pytest.mark.parametrize('kind',['pending','clash'])
def test_two_jobs_save_the_same_event_or_trade_pair_once(monkeypatch,kind):
    import socket
    from uuid import uuid4
    from app.services.mira.briefing import BriefingFacts,save_briefing
    monkeypatch.setattr(socket.socket,'connect',lambda *a:pytest.fail('Website network forbidden'))
    async def forbidden(*a,**kw):
        raise AssertionError('Fetcher forbidden')
    monkeypatch.setattr('app.services.dashboard.nav._fetch_nav_history_uncached',forbidden)
    url=os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL required')
    engine=create_engine(url)
    now=datetime.now(timezone.utc)
    with Session(engine) as db:
        user=User(phone_number='+919000000064',created_at=now);db.add(user);db.flush()
        uid=user.id
        db.add(MiraPreference(user_id=uid,last_seen_at=now-timedelta(days=2)));db.commit()
    facts={'nav_as_of':now.date().isoformat(),'price_dates':{'invented':now.date().isoformat()},'holdings_mark':{}}
    if kind=='pending':
        facts.update(pending=True,event_id=str(uuid4()))
    else:
        facts.update(clash={'members':[str(uuid4()),str(uuid4())],'family_key':'invented'},
            sale_id=str(uuid4()),buy_id=str(uuid4()))
    value=BriefingFacts(now-timedelta(days=1),now,facts,{'en':'Invented sentence','hi':'Invented sentence'},None)
    barrier=Barrier(2)
    def save_one():
        with Session(engine) as db:
            user=db.get(User,uid)
            barrier.wait(timeout=10)
            row=save_briefing(db,user,value)
            saved=row is not None
            db.commit()
            return saved
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(save_one) for _ in range(2)]
            assert sorted(f.result(timeout=20) for f in futures)==[False,True]
        with Session(engine) as db:
            rows=list(db.scalars(select(MiraBriefing).where(MiraBriefing.user_id==uid)))
            assert len(rows)==1 and rows[0].facts_json==facts
    finally:
        with Session(engine) as db:
            db.execute(delete(MiraBriefing).where(MiraBriefing.user_id==uid))
            db.execute(delete(MiraPreference).where(MiraPreference.user_id==uid))
            db.execute(delete(User).where(User.id==uid));db.commit()
        engine.dispose()
