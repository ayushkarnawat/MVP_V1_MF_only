"""API checks for Claude to run; service tests run in the Codex lane."""
from datetime import datetime, timezone
from types import SimpleNamespace as NS
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.mira import router
from app.api.mira.status import consented_user, enabled_user
from app.db.session import get_db
from app.models.user import User


@pytest.fixture
def api(db_session, monkeypatch):
    import socket
    original=socket.socket.connect
    def local_only(sock,address):
        if isinstance(address,tuple) and address[0] in {'127.0.0.1','::1'}:
            return original(sock,address)
        pytest.fail('Network forbidden')
    monkeypatch.setattr(socket.socket, 'connect', local_only)
    async def forbidden(*a, **kw):
        raise AssertionError('Fetcher forbidden')
    monkeypatch.setattr('app.services.dashboard.nav._fetch_nav_history_uncached', forbidden)
    db = db_session
    user = User(phone_number='+919000000061', created_at=datetime.now(timezone.utc))
    db.add(user); db.flush()
    app = FastAPI()
    app.state.user = user
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[enabled_user] = lambda: user
    app.dependency_overrides[consented_user] = lambda: user
    monkeypatch.setattr('app.services.mira.briefing.load_status', lambda *a: NS(enabled=True, consent={'mira': None}, popup=True, language='en'))
    with TestClient(app) as client:
        yield client


def test_without_consent_briefing_is_204(api):
    assert api.get('/mira/briefing').status_code == 204


def test_reaction_other_household_or_missing_is_404(api):
    response = api.post('/mira/reactions', json=dict(target='briefing', id=str(uuid4()), value='useful'))
    assert response.status_code == 404


def test_unknown_reaction_is_422(api):
    assert api.post('/mira/reactions', json=dict(target='briefing', id=str(uuid4()), value='invented')).status_code == 422


@pytest.mark.parametrize('value',['change','forget','no'])
def test_memory_screen_actions_are_204(api,db_session,value):
    from app.models.mira import MiraMemory
    from sqlalchemy import select
    user=db_session.scalar(select(User))
    row=MiraMemory(user_id=user.id,kind='style',text_encrypted='invented')
    db_session.add(row);db_session.flush()
    assert api.post('/mira/reactions',json=dict(target='memory',id=str(row.id),value=value)).status_code==204
    assert (db_session.get(MiraMemory,row.id) is not None)==(value=='change')


@pytest.mark.parametrize('target,value',[('memory','right'),('memory','yes'),('suggestion','makes_sense'),
    ('suggestion','does_not'),('briefing','not_useful'),('turn','both_right')])
def test_screen_reactions_are_validated_before_missing_target(api,target,value):
    assert api.post('/mira/reactions',json=dict(target=target,id=str(uuid4()),value=value)).status_code==404


@pytest.mark.parametrize('target,value,saved', [('briefing','useful','useful'),
    ('briefing','not_useful','not_useful'),('briefing','both_right','both_right'),
    ('suggestion','makes_sense','useful'),('suggestion','does_not','not_useful')])
def test_reaction_204_persists_value_and_undo_restores_it(api,db_session,target,value,saved):
    from app.models.mira import MiraBriefing,MiraSuggestion
    from sqlalchemy import select
    now=datetime.now(timezone.utc)
    user=api.app.state.user
    if target=='briefing':
        row=MiraBriefing(user_id=user.id,since=now,until=now,
            facts_json={'clash':{'members':[str(uuid4()),str(uuid4())],'family_key':'invented'}})
    else:
        row=MiraSuggestion(user_id=user.id,kind='invented',rule_version='test')
    db_session.add(row);db_session.flush()
    body=dict(target=target,id=str(row.id),value=value)
    assert api.post('/mira/reactions',json=body).status_code==204
    db_session.refresh(row)
    assert row.reaction==saved
    history=[r for r in db_session.scalars(select(MiraBriefing))
        if r.facts_json.get('target_id')==str(row.id)]
    assert len(history)==1 and history[0].facts_json['value']==value
    assert api.post('/mira/reactions',json={**body,'value':'undo'}).status_code==204
    db_session.refresh(row)
    assert row.reaction is None
    db_session.refresh(history[0])
    assert history[0].facts_json['undone'] is True


@pytest.mark.parametrize('value',['right','yes'])
def test_memory_confirmation_204_is_saved(api,db_session,value):
    from app.models.mira import MiraMemory,MiraThread,MiraTurn
    from app.services.import_.crypto import encrypt_bytes
    thread=MiraThread(user_id=api.app.state.user.id);db_session.add(thread);db_session.flush()
    turn=MiraTurn(user_id=api.app.state.user.id,thread_id=thread.id,question_encrypted=encrypt_bytes(b'invented'),language='en',route_step='pattern')
    db_session.add(turn);db_session.flush()
    row=MiraMemory(user_id=api.app.state.user.id,kind='style',text_encrypted=encrypt_bytes(b'invented'),source_turn_id=turn.id)
    db_session.add(row);db_session.flush()
    assert api.post('/mira/reactions',json=dict(target='memory',id=str(row.id),value=value)).status_code==204
    db_session.refresh(row)
    assert row.confirmed_at is not None


def test_turn_both_right_204_saves_the_displayed_clash(api,db_session):
    from datetime import date,timedelta
    from decimal import Decimal as D
    from sqlalchemy import select
    from app.models.enums import TransactionType as T,ImportStatus
    from app.models.user import HouseholdMember
    from app.models.folio import Folio
    from app.models.imports import Import
    from app.models.reference import Scheme
    from app.models.transaction import Transaction
    from app.models.mira import MiraThread,MiraTurn,MiraFeedback,MiraBriefing
    from app.services.mira.family_clash import find_clashes
    from app.services.mira.dates import today_ist
    user=api.app.state.user;today=today_ist();now=datetime.now(timezone.utc)
    scheme=Scheme(name='Invented API Fund',amc_name='Invented AMC',family_key='invented-api',
        sebi_category='Equity Scheme - Flexi Cap Fund',plan_type='direct',option_kind='growth')
    db_session.add(scheme);db_session.flush()
    for index in (0,1):
        person=HouseholdMember(user_id=user.id,name=f'Invented Adult {index}',created_at=now)
        db_session.add(person);db_session.flush()
        folio=Folio(household_member_id=person.id,scheme_id=scheme.id,folio_number=f'SYN-API-{index}',last_seen_as_of=today)
        imported=Import(household_member_id=person.id,status=ImportStatus.IMPORT_SUCCESSFUL,uploaded_at=now)
        db_session.add_all([folio,imported]);db_session.flush()
        rows=[(T.PURCHASE,today-timedelta(days=20),D('10000'),D('100')),
              (T.REDEMPTION,today-timedelta(days=1),D('5000'),D('50'))] if index==0 else [(T.PURCHASE,today,D('1000'),D('10'))]
        for kind,on,amount,units in rows:
            db_session.add(Transaction(folio_id=folio.id,import_id=imported.id,type=kind,date=on,amount=amount,units=units,nav=D('100')))
    db_session.flush()
    clash=find_clashes(db_session,user,today)[0]
    thread=MiraThread(user_id=user.id);db_session.add(thread);db_session.flush()
    turn=MiraTurn(user_id=user.id,thread_id=thread.id,question_encrypted='invented',language='en',route_step='pattern',
        created_at=now,blocks=[b.model_dump(mode='json') for b in clash.blocks('en')])
    db_session.add(turn);db_session.flush()
    assert api.post('/mira/reactions',json=dict(target='turn',id=str(turn.id),value='both_right')).status_code==204
    feedback=db_session.scalar(select(MiraFeedback).where(MiraFeedback.turn_id==turn.id))
    assert feedback is not None and feedback.reason_code=='both_right' and not feedback.helpful
    audit=next(r for r in db_session.scalars(select(MiraBriefing)) if r.facts_json.get('target_id')==str(turn.id))
    assert audit.facts_json['clash']==clash.facts['clash'] and audit.facts_json['value']=='both_right'
