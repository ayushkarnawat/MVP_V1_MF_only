"""Two transactions cannot both reserve the last member allowance."""

import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.db.base import Base
from app.models.app_settings import AppSetting, FeatureFlag
from app.models.mfc_hit import MfcHit
from app.models.user import HouseholdMember, User
from app.services import mfc_quota
from app.services.settings import clear_settings_cache

pytestmark = pytest.mark.postgres


@pytest.mark.parametrize("cap", ["member", "family", "budget"])
def test_two_threads_reserving_last_hit_only_one_succeeds(monkeypatch, cap):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset; Postgres unavailable")
    schema = "mfc_quota_" + uuid.uuid4().hex
    admin = create_engine(url)
    with admin.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
        # Migration 0076 installs pg_trgm in public; a fresh test database may not have run it yet.
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm SCHEMA public"))
    # `public` stays on the path for extension objects (pg_trgm's gin_trgm_ops, used by the
    # schemes trigram index); the translate map keeps every table, and create_all's existence
    # check, inside the private schema even when public holds migrated tables of the same name.
    engine = create_engine(url, connect_args={"options": f"-csearch_path={schema},public"}, pool_size=3,
                           execution_options={"schema_translate_map": {None: schema}})
    factory = sessionmaker(bind=engine, autoflush=False)
    try:
        Base.metadata.create_all(engine)
        now = datetime(2026, 12, 4, tzinfo=timezone.utc)
        with factory() as db:
            user = User(id=uuid.uuid4(), phone_number="+919000000112", created_at=now)
            db.add(user)
            db.flush()
            other_user = user
            if cap == "budget":
                other_user = User(id=uuid.uuid4(), phone_number="+919000000113", created_at=now)
                db.add(other_user)
                db.flush()
            members = [HouseholdMember(id=uuid.uuid4(), user_id=owner.id, name=name, created_at=now)
                       for owner, name in ((user, "Rahul"), (other_user, "Priya"))]
            db.add_all([*members, FeatureFlag(key="mfcentral", environment=settings.environment, on=True, approved_by="ops"),
                AppSetting(key="mfc.quota.member_pulls", value=1 if cap == "member" else 2, effective_from=now.date(), approved_by="ops"),
                AppSetting(key="mfc.quota.family_pulls_per_month", value=1 if cap == "family" else 6, effective_from=now.date(), approved_by="ops"),
                AppSetting(key="mfc.quota.yearly_budget", value=1 if cap == "budget" else 12500, effective_from=now.date(), approved_by="ops"),
                AppSetting(key="mfc.quota.reserve", value=0, effective_from=now.date(), approved_by="ops")])
            db.commit()
            member_ids = [member.id for member in members]
        original = mfc_quota.check

        def slow_check(*args, **kwargs):
            answer = original(*args, **kwargs)
            time.sleep(0.15)
            return answer
        monkeypatch.setattr(mfc_quota, "check", slow_check)
        barrier = threading.Barrier(2)

        def reserve(index):
            with factory() as db:
                barrier.wait(timeout=10)
                try:
                    mfc_quota.reserve_hit(db, member_ids[0 if cap == "member" else index], f"invented-{index}", now)
                    db.commit()
                    return "reserved"
                except mfc_quota.QuotaRefused:
                    db.rollback()
                    return "refused"
        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(reserve, range(2)))
        assert sorted(results) == ["refused", "reserved"]
        with factory() as db:
            assert db.query(MfcHit).count() == 1
    finally:
        clear_settings_cache()
        engine.dispose()
        with admin.begin() as conn:
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()
