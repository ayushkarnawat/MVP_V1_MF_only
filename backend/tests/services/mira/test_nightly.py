from datetime import datetime, timedelta, timezone

from app.models.mira import (
    MiraFeedback,
    MiraJob,
    MiraJobStep,
    MiraMemory,
    MiraSuggestion,
    MiraThread,
    MiraTurn,
    MiraUsageDaily,
)
from app.models.user import User
from app.services.import_.crypto import encrypt_bytes
from app.services.mira.dates import IST, day_ist
from app.services.mira.nightly import run_nightly


class _SessionBox:
    def __init__(self, db):
        self._db = db

    def __enter__(self):
        return self._db

    def __exit__(self, *args):
        return False

    def commit(self):
        self._db.flush()


def _make_user(db, phone='+919000000120'):
    user = User(phone_number=phone, created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    return user


def test_nightly_applies_each_keep_period(db_session):
    user = _make_user(db_session)
    now = datetime(2026, 12, 30, 1, 45, tzinfo=IST)
    now_utc = now.astimezone(timezone.utc)

    thread = MiraThread(user_id=user.id, saved=True, created_at=now_utc - timedelta(days=10))
    db_session.add(thread)
    db_session.flush()
    old_turn = MiraTurn(
        user_id=user.id,
        thread_id=thread.id,
        question_encrypted=encrypt_bytes(b'Old question'),
        language='en',
        route_step='pattern',
        created_at=now_utc - timedelta(hours=25),
    )
    db_session.add(old_turn)
    db_session.flush()

    old_offer = MiraMemory(user_id=user.id, kind='limit', text_encrypted=encrypt_bytes(b'No fund > 20%'), source_turn_id=old_turn.id, confirmed_at=None)
    old_fb = MiraFeedback(turn_id=old_turn.id, helpful=True, created_at=now_utc - timedelta(days=366))
    new_fb = MiraFeedback(turn_id=old_turn.id, helpful=True, created_at=now_utc - timedelta(days=10))
    old_usage = MiraUsageDaily(user_id=user.id, day=day_ist(now_utc) - timedelta(days=91), questions=3)
    new_usage = MiraUsageDaily(user_id=user.id, day=day_ist(now_utc) - timedelta(days=10), questions=2)
    old_job = MiraJob(user_id=user.id, kind='note', status='done', created_at=now_utc - timedelta(days=400), confirmed_at=now_utc - timedelta(days=400))
    waiting_job = MiraJob(user_id=user.id, kind='note', status='ready', created_at=now_utc - timedelta(hours=25), expires_at=now_utc - timedelta(hours=1), preview_encrypted='x')
    old_sugg = MiraSuggestion(user_id=user.id, kind='rebalance', rule_version='1', created_at=now_utc - timedelta(days=365 * 5 + 5))
    new_sugg = MiraSuggestion(user_id=user.id, kind='rebalance', rule_version='1', created_at=now_utc - timedelta(days=30))
    db_session.add_all([old_offer, old_fb, new_fb, old_usage, new_usage, old_job, waiting_job, old_sugg, new_sugg])
    db_session.flush()
    db_session.add(MiraJobStep(job_id=old_job.id, step_no=0, action='add', target_kind='note', target_id='1'))
    db_session.flush()

    res = run_nightly(now, session_factory=lambda: _SessionBox(db_session))
    assert res['failed'] == []
    assert res['left'] == []
    assert res['counts']['memory_offers'] == 1
    assert res['counts']['feedback'] == 1
    assert res['counts']['usage'] == 1
    assert res['counts']['old_jobs'] == 1
    assert res['counts']['waiting_jobs'] == 1
    assert res['counts']['suggestions'] == 1

    assert db_session.get(MiraMemory, old_offer.id) is None
    assert db_session.get(MiraFeedback, old_fb.id) is None
    assert db_session.get(MiraFeedback, new_fb.id) is not None
    assert db_session.get(MiraUsageDaily, (user.id, old_usage.day)) is None
    assert db_session.get(MiraUsageDaily, (user.id, new_usage.day)) is not None
    assert db_session.get(MiraJob, old_job.id) is None
    assert db_session.get(MiraJob, waiting_job.id).status == 'expired'
    assert db_session.get(MiraSuggestion, old_sugg.id) is None
    assert db_session.get(MiraSuggestion, new_sugg.id) is not None

    # A second run the same night does nothing twice.
    second = run_nightly(now, session_factory=lambda: _SessionBox(db_session))
    assert all(v == 0 for v in second['counts'].values())


def test_nightly_stays_inside_0130_to_0530(db_session):
    start = datetime(2026, 12, 30, 1, 45, tzinfo=IST)
    ticks = iter([
        datetime(2026, 12, 30, 1, 45, tzinfo=IST),
        datetime(2026, 12, 30, 2, 0, tzinfo=IST),
        datetime(2026, 12, 30, 5, 30, tzinfo=IST),
    ])
    res = run_nightly(start, session_factory=lambda: _SessionBox(db_session), clock=lambda: next(ticks))
    assert list(res['counts']) == ['unsaved_threads', 'saved_threads']
    assert res['left'] == [
        'memory_offers',
        'feedback',
        'usage',
        'old_jobs',
        'waiting_jobs',
        'suggestions',
        'watches',
        'reminders',
    ]
