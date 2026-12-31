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

    ids = {name: row.id for name, row in dict(old_offer=old_offer, old_fb=old_fb, new_fb=new_fb, old_job=old_job, waiting_job=waiting_job, old_sugg=old_sugg, new_sugg=new_sugg).items()}
    days = (old_usage.day, new_usage.day)
    user_id = user.id
    res = run_nightly(now, session_factory=lambda: _SessionBox(db_session))
    assert res['failed'] == []
    assert res['left'] == []
    assert res['counts']['memory_offers'] == 1
    assert res['counts']['feedback'] == 1
    assert res['counts']['usage'] == 1
    assert res['counts']['old_jobs'] == 1
    assert res['counts']['waiting_jobs'] == 1
    assert res['counts']['suggestions'] == 1

    assert db_session.get(MiraMemory, ids['old_offer']) is None
    assert db_session.get(MiraFeedback, ids['old_fb']) is None
    assert db_session.get(MiraFeedback, ids['new_fb']) is not None
    assert db_session.get(MiraUsageDaily, (user_id, days[0])) is None
    assert db_session.get(MiraUsageDaily, (user_id, days[1])) is not None
    assert db_session.get(MiraJob, ids['old_job']) is None
    assert db_session.get(MiraJob, ids['waiting_job']).status == 'expired'
    assert db_session.get(MiraSuggestion, ids['old_sugg']) is None
    assert db_session.get(MiraSuggestion, ids['new_sugg']) is not None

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
        'briefings',
        'world_events',
        'watches',
        'reminders',
        'suggestions_later',
    ]


def test_nightly_cutoff_inside_long_part(db_session, monkeypatch):
    from app.models.mira import MiraWatch
    import app.services.mira.watches as watches_mod

    u1 = _make_user(db_session, '+919000000121')
    u2 = _make_user(db_session, '+919000000122')
    w1 = MiraWatch(user_id=u1.id, member_id=None, skill_key='portfolio.total_value',
                   inputs={}, condition={'key': 'total', 'op': 'gt', 'value': '1000'}, active=True)
    w2 = MiraWatch(user_id=u2.id, member_id=None, skill_key='portfolio.total_value',
                   inputs={}, condition={'key': 'total', 'op': 'gt', 'value': '1000'}, active=True)
    db_session.add_all([w1, w2])
    db_session.flush()

    seen = []
    monkeypatch.setattr(watches_mod, 'evaluate_watch', lambda db, watch, now: seen.append(watch.id) or False)

    start = datetime(2026, 12, 30, 1, 45, tzinfo=IST)
    # 12 ticks at 02:00 IST (11 parts + 1st watch), then 05:30 IST before 2nd watch.
    ticks = iter([datetime(2026, 12, 30, 2, 0, tzinfo=IST)] * 12 + [datetime(2026, 12, 30, 5, 30, tzinfo=IST)])
    res = run_nightly(start, session_factory=lambda: _SessionBox(db_session), clock=lambda: next(ticks))
    assert seen == [min(w1.id, w2.id)]      # they are taken by id, and ids are random
    assert res['left'] == ['watches', 'reminders', 'suggestions_later']


def test_nightly_just_after_midnight_ist(db_session):
    # 18:35 UTC on 30 Dec = 00:05 IST on 31 Dec.
    now_utc = datetime(2026, 12, 30, 18, 35, tzinfo=timezone.utc)
    res = run_nightly(now_utc, session_factory=lambda: _SessionBox(db_session))
    assert res['failed'] == []
    assert res['left'] == []


def test_nightly_checks_how_older_suggestions_did(db_session):
    from datetime import date
    from decimal import Decimal
    from app.models.reference import NavHistory, Scheme
    from app.services.mira.suggest_record import record_suggestion
    user = _make_user(db_session, '+919000000123')
    fund = Scheme(name='Made Up Fund Growth', amc_name='Made Up AMC', sebi_category='Equity Scheme - Large Cap Fund',
                  plan_type='direct', option_kind='growth', is_active=True)
    db_session.add(fund)
    db_session.flush()
    db_session.add_all([NavHistory(scheme_id=fund.id, date=date(2026, 11, 13), nav=Decimal('100')),
                        NavHistory(scheme_id=fund.id, date=date(2026, 12, 29), nav=Decimal('90'))])
    row = record_suggestion(db_session, user.id, kind='buy', scheme_id=fund.id, amount=Decimal('10000'), reasons=[], risks=[],
                            created_at=datetime(2026, 11, 13, 10, tzinfo=timezone.utc))
    start = datetime(2026, 12, 30, 1, 45, tzinfo=IST)
    first = run_nightly(start, session_factory=lambda: _SessionBox(db_session))
    assert first['failed'] == [] and first['counts']['suggestions_later'] == 1
    assert row.later_result_json['fund_return_pct'] == '-10.00'
    second = run_nightly(start + timedelta(days=1), session_factory=lambda: _SessionBox(db_session))
    assert second['counts']['suggestions_later'] == 0
