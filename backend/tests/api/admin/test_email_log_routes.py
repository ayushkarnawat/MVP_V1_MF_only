from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.api.admin.email import router
from app.models.notifications import NotificationDelivery, NotificationKind
from tests.api.admin.test_content_routes import api, engine  # noqa: F401


def test_email_sent_count_matches_filtered_rows(api, engine):
    api.app.include_router(router)
    now = datetime.now(timezone.utc)
    with Session(engine) as db:
        db.add(NotificationKind(
            key="example_email", label="Example email", channels=["email"], default_on={},
            can_turn_off=True, email_mode="immediate", template_key="example_email", sort_order=1,
        ))
        db.flush()
        for key, sent_at, status in (
            ("sent", now - timedelta(days=1), "sent"),
            ("bounced", now - timedelta(days=2), "bounced"),
            ("pending", None, "pending"),
            ("old", now - timedelta(days=31), "sent"),
            ("future", now + timedelta(days=1), "sent"),
        ):
            db.add(NotificationDelivery(
                kind="example_email", channel="email", status=status, sent_at=sent_at,
                created_at=now - timedelta(days=2), dedupe_key=key,
            ))
        db.commit()
    filtered = api.get("/admin/api/email/log?status=sent")
    default = api.get("/admin/api/email/log")
    tiles = api.get("/admin/api/email/tiles")
    assert filtered.status_code == default.status_code == tiles.status_code == 200
    assert tiles.json()["sent"] == len(filtered.json()) == 2
    assert any(row["came_back"] for row in filtered.json())
    assert len(default.json()) == 5
