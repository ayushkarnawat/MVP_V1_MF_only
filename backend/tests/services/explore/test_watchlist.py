import io
import json
import importlib.util
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID
from zipfile import ZipFile

import pytest
from fastapi import HTTPException
from sqlalchemy import select, text, inspect, create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations

from app.models.journal import PortfolioEvent
from app.models.notifications import Notification, NotificationDelivery, NotificationKind
from app.models.reference import NavHistory, Scheme, SchemeTer
from app.models.user import User

NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
UID, OTHER, SID = UUID(int=301), UUID(int=302), UUID(int=303)
KINDS = {"watchlist_manager_change", "watchlist_cost_change", "watchlist_exit_load_change",
         "watchlist_big_portfolio_change", "watchlist_month_published"}


@pytest.fixture
def watch_db(db_session):
    db_session.add_all([User(id=UID, phone_number="+919100000301", created_at=NOW),
                        User(id=OTHER, phone_number="+919100000302", created_at=NOW),
                        Scheme(id=SID, name="Cedar Growth", amc_name="Cedar AMC", sebi_category="Flexi Cap Fund")])
    db_session.flush()
    db_session.add_all([NavHistory(scheme_id=SID, date=date.fromisoformat(day), nav=Decimal(nav))
                        for day, nav in [("2023-11-30", "10"), ("2025-11-30", "12"),
                                         ("2026-11-30", "20"), ("2026-12-01", "999")]])
    db_session.add_all([SchemeTer(scheme_id=SID, reference_period=date(2026, 9, 1), ter_value=Decimal("1")),
                        SchemeTer(scheme_id=SID, reference_period=date(2026, 10, 1), ter_value=Decimal("0.65"))])
    from app.services.notifications.kinds import KIND_SEED
    db_session.add_all([NotificationKind(**asdict(kind)) for kind in KIND_SEED if kind.key in KINDS])
    db_session.flush()
    return db_session


def add(db, user=UID, alerts=False):
    from app.services.explore.watchlist import put_watchlist
    return put_watchlist(db, user, SID, alerts=alerts, now=NOW)


def event(db, **changes):
    values = dict(user_id=UID, kind="manager_changed", subject=str(SID), occurred_on=NOW.date(),
                  facts={"fund": "Cedar Growth", "managers": "Example Manager"},
                  dedupe_key="manager:cedar:2026-11", created_at=NOW)
    values.update(changes)
    row = PortfolioEvent(**values)
    db.add(row)
    db.flush()
    return row


def payload(db, user=UID):
    from app.services.explore.watchlist import get_watchlist
    return get_watchlist(db, user, now=NOW).model_dump(mode="json")


def test_add_is_idempotent(watch_db):
    from app.models.user import UserWatchlist
    first = add(watch_db)
    from app.services.explore.watchlist import put_watchlist
    put_watchlist(watch_db, UID, SID, alerts=True, now=NOW + timedelta(days=1))
    rows = watch_db.scalars(select(UserWatchlist)).all()
    assert len(rows) == 1 and rows[0].alerts is True
    assert rows[0].added_at.replace(tzinfo=timezone.utc) == first.added_at


def test_added_at_preserves_instant_in_ist(watch_db):
    from app.services.explore.watchlist import put_watchlist
    ist = timezone(timedelta(hours=5, minutes=30))
    result = put_watchlist(watch_db, UID, SID, alerts=False, now=NOW.astimezone(ist))
    assert result.added_at == NOW
    assert payload(watch_db)["rows"][0]["added_at"] == "2026-11-30T12:00:00Z"


def test_explore_has_no_float_usage():
    from tests.services.fund_page.test_fund_page_no_float import _violations
    root = Path(__file__).parents[3] / "app"
    files = [*(root / "services/explore").glob("*.py"), *(root / "services/metrics").glob("*.py"),
             root / "api/explore_watchlist.py"]
    assert [v for path in files for v in _violations(path)] == []


def test_delete_is_idempotent_and_only_own_rows(watch_db):
    from app.services.explore.watchlist import delete_watchlist
    from app.models.user import UserWatchlist
    add(watch_db)
    delete_watchlist(watch_db, OTHER, SID)
    assert watch_db.get(UserWatchlist, (UID, SID)) is not None
    add(watch_db, OTHER)
    delete_watchlist(watch_db, OTHER, SID)
    assert watch_db.get(UserWatchlist, (UID, SID)) is not None
    delete_watchlist(watch_db, UID, SID)
    delete_watchlist(watch_db, UID, SID)
    assert watch_db.get(UserWatchlist, (UID, SID)) is None


def test_unknown_scheme_is_404(watch_db):
    from app.services.explore.watchlist import put_watchlist
    with pytest.raises(HTTPException) as error:
        put_watchlist(watch_db, UID, OTHER, alerts=False, now=NOW)
    assert error.value.status_code == 404


def test_included_in_data_export(watch_db):
    from app.services.admin.user_data import export_bytes
    add(watch_db, alerts=True)
    add(watch_db, OTHER)
    with ZipFile(io.BytesIO(export_bytes(watch_db, UID))) as archive:
        rows = json.loads(archive.read("user_watchlist.json"))
    assert len(rows) == 1
    assert rows[0]["user_id"] == str(UID) and rows[0]["scheme_id"] == str(SID)
    assert rows[0]["alerts"] is True


def test_cascade_on_account_deletion(watch_db):
    from app.services.auth.account_deletion import hard_delete_expired_accounts
    from app.models.user import UserWatchlist
    add(watch_db)
    add(watch_db, OTHER)
    user = watch_db.get(User, UID)
    user.pending_deletion, user.deletion_scheduled_at = True, NOW
    watch_db.commit()
    assert hard_delete_expired_accounts(watch_db, now=NOW) == 1
    assert watch_db.get(User, UID) is None
    assert watch_db.scalar(select(UserWatchlist).where(UserWatchlist.user_id == UID)) is None
    assert watch_db.get(UserWatchlist, (OTHER, SID)) is not None


def test_prepared_erasure_cleans_watchlist(watch_db):
    from app.services.admin.user_data import prepare_erasure
    from app.models.user import UserWatchlist
    add(watch_db)
    prepare_erasure(watch_db, UID)
    assert watch_db.scalar(select(UserWatchlist)) is None


def test_golden_stored_prices_returns_and_month_lines(watch_db):
    add(watch_db)
    event(watch_db)
    event(watch_db, user_id=OTHER, dedupe_key="other-manager-event")
    event(watch_db, kind="fund_under_small", dedupe_key="private-event", facts={"value": "private"})
    event(watch_db, occurred_on=date(2026, 10, 31), dedupe_key="old-event")
    event(watch_db, occurred_on=date(2026, 12, 1), dedupe_key="future-event")
    assert payload(watch_db) == json.loads((Path(__file__).parents[2] / "golden/explore/watchlist.json").read_text())


def test_too_new_and_missing_data_are_null(watch_db):
    add(watch_db)
    watch_db.query(NavHistory).filter(NavHistory.date < date(2026, 1, 1)).delete()
    row = payload(watch_db)["rows"][0]
    assert row["return_1y_pct"] is None and row["return_3y_pct"] is None
    assert row["what_changed"] == []
    watch_db.query(NavHistory).delete()
    watch_db.query(SchemeTer).delete()
    row = payload(watch_db)["rows"][0]
    assert row["nav"] is None and row["nav_date"] is None and row["cost"] is None


def test_wrong_user_cannot_read_other_list(watch_db):
    add(watch_db)
    assert payload(watch_db, OTHER)["rows"] == []


def test_alert_fires_on_manager_change(watch_db):
    from app.services.explore.watchlist import emit_watchlist_alerts
    from app.services.notifications.preferences import PreferencesIn, PreferenceItem, write_preferences
    add(watch_db, alerts=True)
    add(watch_db, OTHER, alerts=True)
    write_preferences(watch_db, UID, PreferencesIn(items=[PreferenceItem(kind="watchlist_manager_change", channel="email", on=True)]))
    row = event(watch_db)
    assert emit_watchlist_alerts(watch_db, row) == 2
    assert emit_watchlist_alerts(watch_db, row) == 0
    # Same public change generated in another account must not notify twice.
    assert emit_watchlist_alerts(watch_db, event(watch_db, user_id=OTHER, dedupe_key="other-account")) == 0
    notes = watch_db.scalars(select(Notification)).all()
    assert {n.account_id for n in notes} == {UID, OTHER}
    assert all(n.kind == "watchlist_manager_change" and n.show_in_app for n in notes)
    assert all(n.link == f"/explore/funds/{SID}" for n in notes)
    assert all("member_id" not in n.facts and "user_id" not in n.facts for n in notes)
    deliveries = watch_db.scalars(select(NotificationDelivery)).all()
    assert len(deliveries) == 1 and deliveries[0].status == "held_for_digest"


def test_no_alert_when_alerts_off(watch_db):
    from app.services.explore.watchlist import emit_watchlist_alerts
    add(watch_db)
    assert emit_watchlist_alerts(watch_db, event(watch_db)) == 0
    assert watch_db.scalars(select(Notification)).all() == []


def test_notification_categories_switchable(watch_db):
    from app.services.explore.watchlist import emit_watchlist_alerts
    from app.services.notifications.preferences import read_preferences, write_preferences, PreferencesIn, PreferenceItem
    kinds = [k for k in read_preferences(watch_db, UID).kinds if k.kind in KINDS]
    assert {k.kind for k in kinds} == KINDS
    assert all(not k.required and not k.in_app.locked and not k.email.locked and not k.email.on for k in kinds)
    add(watch_db, alerts=True)
    write_preferences(watch_db, UID, PreferencesIn(items=[PreferenceItem(kind="watchlist_manager_change", channel="in_app", on=False)]))
    assert emit_watchlist_alerts(watch_db, event(watch_db)) == 0


def test_historical_or_unrelated_event_does_not_alert(watch_db):
    from app.services.explore.watchlist import emit_watchlist_alerts
    add(watch_db, alerts=True)
    assert emit_watchlist_alerts(watch_db, event(watch_db, from_history=True)) == 0
    assert emit_watchlist_alerts(watch_db, event(watch_db, kind="scheme_changed", dedupe_key="other-kind")) == 0


def test_migration_sqlite_round_trip_and_false_default():
    from app.models.user import UserWatchlist
    spec = importlib.util.spec_from_file_location("watch_migration", Path(__file__).parents[3] / "alembic/versions/0080_x2_user_watchlist.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.down_revision == "0079"
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            User.__table__.create(connection)
            Scheme.__table__.create(connection)
            NotificationKind.__table__.create(connection)
            with Operations.context(MigrationContext.configure(connection)):
                module.upgrade()
                assert set(connection.execute(select(NotificationKind.key)).scalars()) == KINDS
                connection.execute(User.__table__.insert().values(id=UID, phone_number="+919100000301", created_at=NOW))
                connection.execute(Scheme.__table__.insert().values(id=SID, name="Cedar", amc_name="Cedar", sebi_category="Flexi Cap"))
                connection.execute(UserWatchlist.__table__.insert().values(user_id=UID, scheme_id=SID))
                assert connection.scalar(select(UserWatchlist.alerts)) is False
                module.downgrade()
                assert "user_watchlist" not in inspect(connection).get_table_names()
                assert connection.execute(select(NotificationKind.key)).all() == []
                module.upgrade()
    finally:
        engine.dispose()


def test_downgrade_with_delivered_notification(watch_db):
    from app.models.admin_modules import EmailEvent
    from app.services.explore.watchlist import emit_watchlist_alerts
    from app.services.notifications.preferences import PreferencesIn, PreferenceItem, write_preferences
    add(watch_db, alerts=True)
    write_preferences(watch_db, UID, PreferencesIn(items=[PreferenceItem(kind="watchlist_manager_change", channel="email", on=True)]))
    emit_watchlist_alerts(watch_db, event(watch_db))
    delivery = watch_db.scalar(select(NotificationDelivery))
    watch_db.add(EmailEvent(provider_id="example-delivery", delivery_id=delivery.id, kind="delivered", at=NOW))
    watch_db.flush()
    spec = importlib.util.spec_from_file_location("watch_migration", Path(__file__).parents[3] / "alembic/versions/0080_x2_user_watchlist.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with Operations.context(MigrationContext.configure(watch_db.connection())):
        module.downgrade()
    assert watch_db.scalar(select(EmailEvent)) is None
    assert watch_db.scalar(select(NotificationDelivery)) is None
    assert watch_db.scalar(select(Notification)) is None
    assert watch_db.get(NotificationKind, "security_account") is not None


def test_model_server_default_is_false_and_user_fk_cascades(watch_db):
    from app.models.user import UserWatchlist
    watch_db.execute(UserWatchlist.__table__.insert().values(user_id=UID, scheme_id=SID))
    assert watch_db.get(UserWatchlist, (UID, SID)).alerts is False
    watch_db.execute(text("DELETE FROM users WHERE id = :id"), {"id": UID.hex})
    assert watch_db.scalar(select(UserWatchlist)) is None


@pytest.mark.parametrize("age,flags", [(9, []), (10, []), (11, ["stale_price"])])
def test_price_staleness_uses_feed_threshold(watch_db, age, flags):
    add(watch_db)
    watch_db.query(NavHistory).filter(NavHistory.date > NOW.date() - timedelta(days=age)).delete()
    watch_db.add(NavHistory(scheme_id=SID, date=NOW.date() - timedelta(days=age), nav=Decimal("10")))
    watch_db.flush()
    assert payload(watch_db)["rows"][0]["data_flags"] == flags
