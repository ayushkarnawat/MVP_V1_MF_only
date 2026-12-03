import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy import create_engine, select, event
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.notifications import NotificationDelivery, NotificationKind
from app.models.user import User
from app.services.notifications import service
from app.services.notifications.kinds import KIND_SEED
from app.services.settings import clear_settings_cache


def test_concurrent_weekly_notifications_share_one_slot(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'cap.db'}", connect_args={"check_same_thread":False,"timeout":10})
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add_all(NotificationKind(**asdict(item)) for item in KIND_SEED)
        owner = User(phone_number="+919555000001", created_at=datetime.now(timezone.utc))
        db.add(owner)
        db.commit()
        owner_id = owner.id
    clear_settings_cache()
    first_planned, release_first, second_entered = threading.Event(), threading.Event(), threading.Event()
    original = service.templates.render_inapp
    def render(kind, facts):
        if facts.get("first"):
            first_planned.set()
            assert release_first.wait(10)
        return original(kind, facts)
    monkeypatch.setattr(service.templates, "render_inapp", render)
    @event.listens_for(engine, "before_cursor_execute")
    def entered(conn, cursor, statement, parameters, context, executemany):
        if threading.current_thread().name.endswith("_1"):
            second_entered.set()
    now = datetime(2026,12,2,6,tzinfo=timezone.utc)
    def send(first):
        with Session(engine) as db:
            service.notify(db, account_id=owner_id, kind="journal_review_due", facts={"first":first}, dedupe_key=str(first), now=now)
            db.commit()
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(send, True)
            assert first_planned.wait(10)
            second = pool.submit(send, False)
            assert second_entered.wait(10)
            # Without serialization the second call commits while the first has
            # already observed count=0; with a DB lock it must wait for commit.
            try:
                second.result(timeout=0.5)
            except TimeoutError:
                pass
            finally:
                release_first.set()
            first.result(timeout=15)
            second.result(timeout=15)
        with Session(engine) as db:
            assert sorted(db.scalars(select(NotificationDelivery.status))) == ["held_for_digest", "pending"]
    finally:
        release_first.set()
        engine.dispose()
        clear_settings_cache()
