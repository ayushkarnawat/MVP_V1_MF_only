import importlib.util
import uuid
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, delete, inspect, select, text
from sqlalchemy.exc import IntegrityError

from app.models.notifications import (
    EmailSuppression, Notification, NotificationDelivery, NotificationKind, NotificationPreference,
)
from app.models.user import HouseholdMember, User
from app.services.notifications.kinds import KIND_SEED

KEYS = [
    "monthly_reminder", "statement_imported", "import_needs_you", "cas_forwarded",
    "registrar_request_update", "report_ready", "journal_review_due", "folio_health_change",
    "tax_lot_turning_long_term", "xray_changes", "vault_storage_full", "product_notice", "security_account",
    "no_statement_member",
    "watchlist_manager_change", "watchlist_cost_change", "watchlist_exit_load_change",
    "watchlist_big_portfolio_change", "watchlist_month_published",
    "sgb_maturity", "asset_value_stale", "rent_renewal", "loan_balance_stale",
    "mira_watch", "personal_reminder",
]


def kind(key):
    return next(item for item in KIND_SEED if item.key == key)


def test_seed_has_exactly_the_contract_keys():
    assert [item.key for item in KIND_SEED] == KEYS
    assert [item.sort_order for item in KIND_SEED] == list(range(1, len(KEYS) + 1))
    assert all(item.label and item.template_key for item in KIND_SEED)


def test_security_account_is_required_email_only():
    item = kind("security_account")
    assert not item.can_turn_off and item.channels == ["email"] and item.email_mode == "immediate"


def test_required_kinds_are_exactly_the_ones_the_spec_marks_not_turn_off():
    assert {item.key for item in KIND_SEED if not item.can_turn_off} == {
        "import_needs_you", "cas_forwarded", "vault_storage_full", "product_notice", "security_account",
    }


@pytest.mark.parametrize("key,channels,email_default,mode", [
    ("monthly_reminder", ["in_app", "email"], True, "immediate"),
    ("statement_imported", ["in_app", "email"], True, "immediate"),
    ("import_needs_you", ["in_app", "email"], True, "immediate"),
    ("cas_forwarded", ["in_app", "email"], True, "immediate"),
    ("registrar_request_update", ["in_app", "email"], True, "weekly_capped"),
    ("report_ready", ["in_app", "email"], True, "immediate"),
    ("journal_review_due", ["in_app", "email"], True, "weekly_capped"),
    ("folio_health_change", ["in_app", "email"], True, "digest"),
    ("tax_lot_turning_long_term", ["in_app", "email"], False, "weekly_capped"),
    ("xray_changes", ["in_app", "email"], True, "digest"),
    ("vault_storage_full", ["in_app", "email"], True, "immediate"),
    ("product_notice", ["in_app"], False, "none"),
    ("security_account", ["email"], True, "immediate"),
    ("no_statement_member", ["in_app", "email"], True, "digest"),
])
def test_catalogue_channels_defaults_and_email_modes_match_the_spec(key, channels, email_default, mode):
    item = kind(key)
    assert item.channels == channels
    assert item.default_on == {"in_app": "in_app" in channels, "email": email_default}
    assert item.email_mode == mode


def test_tax_lot_email_is_off_by_default():
    assert kind("tax_lot_turning_long_term").default_on["email"] is False


def test_every_kind_has_a_template_key_present_in_templates():
    templates = pytest.importorskip("app.services.notifications.templates")
    assert {item.template_key for item in KIND_SEED} <= set(templates.DEFAULT_TEMPLATES)


@pytest.fixture
def accounts(db_session):
    db_session.add_all(NotificationKind(**asdict(item)) for item in KIND_SEED if item.key != "security_account")
    users = [User(phone_number=f"+91000000000{number}", created_at=datetime(2026, 1, 1, tzinfo=timezone.utc)) for number in (1, 2)]
    db_session.add_all(users)
    db_session.flush()
    return users


def notification(account_id, dedupe_key):
    return Notification(account_id=account_id, kind="statement_imported", title="Statement imported", body="Statement ready", facts={}, dedupe_key=dedupe_key)


def test_dedupe_is_unique_per_account(db_session, accounts):
    db_session.add(notification(accounts[0].id, "same-key"))
    db_session.flush()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(notification(accounts[0].id, "same-key"))
        db_session.flush()
    db_session.add(notification(accounts[1].id, "same-key"))
    db_session.flush()
    assert len(db_session.scalars(select(Notification)).all()) == 2


def test_preaccount_security_delivery_needs_no_notification_or_account(db_session, accounts):
    delivery = NotificationDelivery(kind="security_account", channel="email", dedupe_key="security-test")
    db_session.add(delivery)
    db_session.flush()
    assert isinstance(delivery.id, uuid.UUID)
    assert delivery.account_id is None and delivery.notification_id is None
    assert delivery.status == "pending" and delivery.attempts == 0


@pytest.mark.parametrize("member_scoped", [False, True])
def test_preference_is_unique_for_each_account_kind_channel_and_member(db_session, accounts, member_scoped):
    members = [HouseholdMember(user_id=accounts[0].id, name=name, created_at=datetime(2026, 1, 1, tzinfo=timezone.utc)) for name in ("Test Alpha", "Test Beta")]
    db_session.add_all(members)
    db_session.flush()
    member_id = members[0].id if member_scoped else None
    values = {"account_id": accounts[0].id, "kind": "monthly_reminder", "channel": "email", "member_id": member_id, "on": True}
    db_session.add(NotificationPreference(**values))
    db_session.flush()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(NotificationPreference(**values))
        db_session.flush()
    db_session.add(NotificationPreference(**{**values, "member_id": members[1].id}))
    db_session.flush()


def test_wildcard_preference_can_hold_account_snooze(db_session, accounts):
    row = NotificationPreference(account_id=accounts[0].id, kind="*", channel="*", on=True, snooze_until=datetime(2026, 12, 10, tzinfo=timezone.utc))
    db_session.add(row)
    db_session.flush()
    assert isinstance(row.id, uuid.UUID) and row.snooze_until is not None


@pytest.mark.parametrize("offset", [None, timezone.utc, timezone(timedelta(hours=5, minutes=30))])
def test_notification_times_round_trip_as_utc_and_support_retention(db_session, accounts, offset):
    instant = datetime(2026, 9, 1, 6, tzinfo=timezone.utc)
    value = instant.replace(tzinfo=None) if offset is None else instant.astimezone(offset)
    row = notification(accounts[0].id, "utc-round-trip")
    row.created_at = row.read_at = value
    snooze = NotificationPreference(account_id=accounts[0].id, kind="*", channel="*", on=True, snooze_until=value)
    delivery = NotificationDelivery(account_id=accounts[0].id, kind="statement_imported", channel="email", dedupe_key="utc-round-trip",
                                    created_at=value, next_attempt_at=value, send_after=value, sent_at=value)
    suppression = EmailSuppression(address_hash="b" * 64, address_masked="b***@e***.test", reason="hard_bounce", first_seen_at=value)
    db_session.add_all([row, snooze, delivery, suppression])
    db_session.commit()
    # Raw SQLite results have no offset; the ORM must restore UTC before use.
    raw = db_session.execute(text("SELECT created_at FROM notifications")).scalar_one()
    assert datetime.fromisoformat(raw).tzinfo is None
    for record, fields in ((row, ("created_at", "read_at")), (snooze, ("snooze_until",)),
                           (delivery, ("created_at", "next_attempt_at", "send_after", "sent_at")),
                           (suppression, ("first_seen_at",))):
        db_session.refresh(record)
        for field in fields:
            actual = getattr(record, field)
            assert actual == instant and actual.tzinfo is timezone.utc
    # Retention also synchronizes objects already loaded in the identity map.
    result = db_session.execute(delete(Notification).where(Notification.created_at < instant + timedelta(days=1)))
    assert result.rowcount == 1


def test_suppression_address_hash_is_unique(db_session):
    db_session.add(EmailSuppression(address_hash="a" * 64, address_masked="a***@e***.test", reason="hard_bounce"))
    db_session.flush()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(EmailSuppression(address_hash="a" * 64, address_masked="a***@e***.test", reason="complaint"))
        db_session.flush()


def test_notification_rows_carry_no_amount_or_fund_name_columns():
    for model in (Notification, NotificationDelivery, NotificationPreference, EmailSuppression):
        assert not {"amount", "fund", "fund_name"} & set(model.__table__.columns.keys())
    assert not {"subject", "body", "html", "code", "token", "password", "link"} & set(NotificationDelivery.__table__.columns.keys())
    assert "facts" in Notification.__table__.columns


def test_seed_rows_are_inserted_by_the_migration(tmp_path):
    path = Path(__file__).resolve().parents[3] / "alembic/versions/0057_notifications.py"
    spec = importlib.util.spec_from_file_location("notifications_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.down_revision == "0056"
    engine = create_engine(f"sqlite:///{(tmp_path / 'notifications.db').as_posix()}")
    try:
        with engine.begin() as connection, Operations.context(MigrationContext.configure(connection)):
            connection.exec_driver_sql("CREATE TABLE users (id CHAR(32) PRIMARY KEY)")
            connection.exec_driver_sql("CREATE TABLE household_members (id CHAR(32) PRIMARY KEY)")
            migration.upgrade()
            assert set(inspect(connection).get_table_names()) == {
                "users", "household_members", "notification_kinds", "notifications", "notification_deliveries", "notification_preferences", "email_suppressions",
            }
            rows = connection.execute(select(NotificationKind.__table__).order_by(NotificationKind.sort_order)).mappings().all()
            assert "no_statement_member" in {row["key"] for row in rows}
            # 0057 seeds the original catalogue; X2 adds its five kinds later.
            assert [dict(row) for row in rows] == [asdict(item) for item in KIND_SEED[:14]]
            # The migrated preference table must also prevent duplicate NULL-member defaults.
            preferences = NotificationPreference.__table__
            values = {"id": uuid.UUID(int=1), "account_id": uuid.UUID(int=10), "kind": "monthly_reminder", "channel": "email", "on": True}
            connection.execute(preferences.insert().values(**values))
            with pytest.raises(IntegrityError), connection.begin_nested():
                connection.execute(preferences.insert().values(**{**values, "id": uuid.UUID(int=2)}))
            migration.downgrade()
            assert set(inspect(connection).get_table_names()) == {"users", "household_members"}
    finally:
        engine.dispose()
