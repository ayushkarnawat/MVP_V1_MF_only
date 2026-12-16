from datetime import date, datetime, timedelta, timezone

from app.models.admin import AdminUser
from app.models.contacts import EscalationEntry
from app.models.notifications import NotificationDelivery, NotificationKind
from app.services.admin import email_admin, reference

NOW = datetime(2026, 12, 16, tzinfo=timezone.utc)


def test_reference_data_to_verify_lists_rows(db_session):
    actor = AdminUser(name="Example Owner", email="owner@example.test", role="owner", status="active")
    db_session.add(actor)
    for status in ("draft", "changed", "verified"):
        db_session.add(EscalationEntry(
            kind="amc", ref_key=status, name="Example Fund", source_url="https://example.test",
            status=status, fetched_at=NOW, verified_on=date(2026, 12, 1) if status != "draft" else None,
        ))
    db_session.commit()
    assert {row["status"] for row in reference.rows(db_session, actor, "escalation")} == {"draft", "changed"}


def test_email_sent_count_matches_filtered_rows(db_session):
    kind = db_session.query(NotificationKind).one().key
    now = datetime.now(timezone.utc)
    for key, sent_at, status in (
        ("sent", now - timedelta(days=1), "sent"),
        ("bounced", now - timedelta(days=2), "bounced"),
        ("pending", None, "pending"),
        ("old", now - timedelta(days=31), "sent"),
        ("future", now + timedelta(days=1), "sent"),
    ):
        db_session.add(NotificationDelivery(
            kind=kind, channel="email", status=status, sent_at=sent_at,
            created_at=now - timedelta(days=2), dedupe_key=key,
        ))
    db_session.commit()
    rows = email_admin.log(db_session, cursor=None, status="sent")
    assert email_admin.tiles(db_session, now).sent == 2
    assert len(rows) == 2
    assert len(email_admin.log(db_session, cursor=None)) == 5
