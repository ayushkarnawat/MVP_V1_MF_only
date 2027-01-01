"""Two workers, one user lock. Run only against the local migrated test database."""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from app.models.mira import MiraGoalProfile, MiraOutgoing
from app.models.user import User
from app.services.mira.goals import save_goals
from app.services.mira.outgoings import OutgoingIn, add
from app.services.mira.schemas import Goal

pytestmark = pytest.mark.postgres


@pytest.mark.parametrize('kind', ['payment', 'goal'])
def test_two_workers_save_once(kind, monkeypatch):
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL required')
    # Database traffic is local; no HTTP clients or models are involved.
    from sqlalchemy.engine import make_url
    assert make_url(url).host in {'localhost', '127.0.0.1', '::1', None}
    import socket
    original = socket.socket.connect
    def local_only(sock, address):
        if isinstance(address, tuple) and address[0] in {'127.0.0.1', '::1'}:
            return original(sock, address)
        raise AssertionError('Website network forbidden')
    monkeypatch.setattr(socket.socket, 'connect', local_only)
    engine = create_engine(url)
    uid = uuid4()
    with Session(engine) as db:
        db.add(User(id=uid, phone_number=f'+91{str(uid.int)[:10]}', created_at=datetime.now(timezone.utc)))
        db.commit()
    barrier = Barrier(2)
    def worker():
        with Session(engine) as db:
            user = db.get(User, uid)
            barrier.wait(timeout=10)
            if kind == 'payment':
                row = add(db, user, OutgoingIn(label='Invented Rent', amount='25000', frequency='monthly',
                    next_date=date(2027,1,1), confirmed=True))
                result = str(row.id)
            else:
                result = save_goals(db, user, [Goal(id='new-car', kind='car', name='Invented Car',
                    amount_today='100000', target_date='2028-01-01', movable=True, on=True)])[0].id
            db.commit()
            return result
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(worker) for _ in range(2)]
            ids = [f.result(timeout=20) for f in futures]
        assert ids[0] == ids[1]
        with Session(engine) as db:
            model = MiraOutgoing if kind == 'payment' else MiraGoalProfile
            rows = list(db.scalars(select(model).where(model.user_id == uid)))
            if kind == 'goal':
                rows = [r for r in rows if r.goal != 'list_saved']
            assert len(rows) == 1
    finally:
        with Session(engine) as db:
            db.execute(delete(MiraOutgoing).where(MiraOutgoing.user_id == uid))
            db.execute(delete(MiraGoalProfile).where(MiraGoalProfile.user_id == uid))
            db.execute(delete(User).where(User.id == uid)); db.commit()
        engine.dispose()
