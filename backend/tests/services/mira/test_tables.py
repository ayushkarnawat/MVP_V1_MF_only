import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

from sqlalchemy import Float, select

from app.db.base import Base
from app.models import mira
from app.models.user import User
from app.services.admin.user_data import USER_DATA, _FIELDS, export_bytes, prepare_erasure
from app.services.admin.settings_catalog import flags
from app.services.settings import KNOWN_FLAG_KEYS
from app.services.import_.crypto import encrypt_bytes


def mira_tables():
    return [t for t in Base.metadata.tables.values() if t.name.startswith("mira_") or t.name == "user_reminders"]


def test_every_mira_table_is_in_user_data_or_named_shared():
    shared = {"mira_world_events", "mira_model_releases", "mira_library_sections"}
    ours = {t.name for t in mira_tables()}
    listed = {e.model.__tablename__ for e in USER_DATA}
    assert len(ours) == 21 and ours - listed == shared
    assert ours - shared <= _FIELDS.keys()


def test_no_float_column_in_mira_tables():
    assert [c for t in mira_tables() for c in t.columns if isinstance(c.type, Float)] == []


def test_flags_known():
    assert {"mira", "mira_model", "mira_checker", "mira_suggestions", "mira_voice", "mira_pictures"} <= set(KNOWN_FLAG_KEYS)


def test_flags_returns_every_known_key(db_session):
    from app.services.admin.settings_catalog import KNOWN_FLAG_KEYS as catalog_keys
    assert {r.key for r in flags(db_session, SimpleNamespace(role="owner"))} == set(catalog_keys)


def seed_owned(db, user):
    """Populate all owned tables, including dependents without a user column."""
    now = datetime.now(timezone.utc)
    thread = mira.MiraThread(user_id=user.id)
    db.add(thread)
    db.flush()
    turn = mira.MiraTurn(thread_id=thread.id, user_id=user.id, question_encrypted=encrypt_bytes(b'Synthetic question'), language="en", route_step="quick")
    job = mira.MiraJob(user_id=user.id, kind="note", status="ready")
    briefing = mira.MiraBriefing(user_id=user.id, since=now, until=now)
    pitch = mira.MiraPitch(user_id=user.id, source_kind="typed", text_encrypted=encrypt_bytes(b'Synthetic pitch'))
    db.add_all([turn, job, briefing, pitch])
    db.flush()
    db.add_all([
        mira.MiraReceipt(user_id=user.id, turn_id=turn.id, skill_key="portfolio.total_value", skill_version=1, rule_version="1"),
        mira.MiraFeedback(turn_id=turn.id, helpful=True),
        mira.MiraUsageDaily(user_id=user.id, day=date.today()),
        *([] if db.get(mira.MiraPreference, user.id) else [mira.MiraPreference(user_id=user.id)]),
        mira.MiraMemory(user_id=user.id, kind="style", text_encrypted=encrypt_bytes(b'Synthetic memory'), source_turn_id=turn.id),
        mira.MiraWatch(user_id=user.id, skill_key="portfolio.total_value"),
        mira.UserReminder(user_id=user.id, title="Check statement", next_on=date.today()),
        mira.MiraGoalProfile(user_id=user.id, goal="home", name="Home", amount=Decimal("100")),
        mira.MiraSuggestion(user_id=user.id, kind="review", rule_version="1"),
        mira.MiraInvestigation(briefing_id=briefing.id, recipe="change"),
        mira.MiraPromise(user_id=user.id, pitch_id=pitch.id, claim_key="return"),
        mira.MiraJobStep(job_id=job.id, step_no=1, action="create", target_kind="note"),
        mira.MiraOutgoing(user_id=user.id, label="Rent", amount_encrypted=encrypt_bytes(b'25000'), frequency="monthly", next_date=date.today()),
    ])
    db.flush()


def test_owned_mira_rows_export_and_erase_without_touching_another_account(db_session):
    users = [User(phone_number=f"+9190000000{i:02}", created_at=datetime.now(timezone.utc)) for i in range(2)]
    db_session.add_all(users)
    db_session.flush()
    for user in users:
        seed_owned(db_session, user)
    assert b"mira_feedback.json" in export_bytes(db_session, users[0].id)
    prepare_erasure(db_session, users[0].id)
    for table in mira_tables():
        if table.name in {"mira_world_events", "mira_model_releases", "mira_library_sections"}:
            continue
        assert len(db_session.execute(select(table)).all()) == 1, table.name
