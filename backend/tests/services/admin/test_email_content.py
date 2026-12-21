from datetime import date, datetime, timedelta, timezone
from unittest.mock import Mock

import pytest
from sqlalchemy import select, func
from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion, EmailEvent
from app.services.admin import content, banners, email_admin
from app.services.notifications.feedback import FeedbackEvent

NOW = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)

@pytest.fixture
def owner(db_session):
    row = AdminUser(name="Owner", email="owner@example.test", role="owner", status="active")
    db_session.add(row)
    db_session.flush()
    return row

def test_feedback_fills_email_events_once(db_session):
    event = FeedbackEvent("ses-1", "bounce", NOW, True)
    assert email_admin.record_events(db_session, [event, event]) == 1
    assert email_admin.record_events(db_session, [event]) == 0
    assert db_session.scalar(select(func.count()).select_from(EmailEvent)) == 1

def test_publish_refused_without_legal_ok(owner, db_session):
    row = content.draft(db_session, owner, kind="consent", key="vault_storing", body={"text":"Consent"}, effective_from=NOW.date(), needs_legal_ok=True, reason="Draft")
    with pytest.raises(PermissionError):
        content.publish(db_session, owner, row.id, reason="Publish")
    assert content.current(db_session, "consent", "vault_storing", on=NOW.date()) is None
    content.approve(db_session, owner, row.id, reason="Legal approved")
    content.publish(db_session, owner, row.id, reason="Publish")
    assert content.current(db_session, "consent", "vault_storing", on=NOW.date()).id == row.id
    assert content.current(db_session, "consent", "vault_storing", on=NOW.date()-timedelta(days=1)) is None

def test_seed_consents_are_drafts(db_session, owner):
    content.seed_consents(db_session, owner)
    content.seed_consents(db_session, owner)
    rows = db_session.scalars(select(ContentVersion)).all()
    # No empty-text mfcentral_fetch placeholder: it could be published by mistake.
    assert {r.key for r in rows} == {"vault_storing", "vault_forwarding"}
    assert all(r.needs_legal_ok and r.status == "draft" for r in rows)


def test_vault_consent_purposes_and_version_one_seed_text(db_session, owner):
    import hashlib
    from app.models.enums import ConsentDocumentType, ConsentPurpose
    approved_sha256 = {
        "vault_storing": "f1fc3ef85ca082f55021613994d9623415e27a226f81d983219514d36ef6459c",
        "vault_forwarding": "4b9a902063decfbfcf854fde229e4b135f7e0bd22a7db8622ff613249a201c03",
    }
    content.seed_consents(db_session, owner)
    content.seed_consents(db_session, owner)
    for key in ("vault_storing", "vault_forwarding"):
        assert ConsentPurpose(key).value == ConsentDocumentType(key).value
        rows = db_session.scalars(select(ContentVersion).where(ContentVersion.key == key)).all()
        assert len(rows) == 1 and rows[0].version == 1
        assert set(rows[0].body) == {"text"}
        assert hashlib.sha256(rows[0].body["text"].encode()).hexdigest() == approved_sha256[key]

def test_banner_window_and_end(db_session, owner):
    row = banners.set_banner(db_session, owner, text="Maintenance", tone="warn", starts_at=NOW, ends_at=NOW+timedelta(hours=1), reason="Planned")
    assert banners.active(db_session, NOW-timedelta(seconds=1)) is None
    assert banners.active(db_session, NOW).id == row.id
    assert banners.active(db_session, NOW+timedelta(hours=1)) is None
    banners.end_banner(db_session, owner, row.id, reason="Done", now=NOW)
    assert banners.active(db_session, NOW) is None

def test_invalid_banner(db_session, owner):
    with pytest.raises(ValueError):
        banners.set_banner(db_session, owner, text="x"*301, tone="info", starts_at=NOW, reason="Invalid")

def test_template_uses_effective_published_version(db_session, owner):
    from app.services.notifications.templates import template_source
    default = template_source("security_account", db=db_session)
    row = content.draft(db_session, owner, kind="email_template", key="security_account", body={"subject":"Updated", "headline":"Hello", "lines":["Body"], "link_path":"/notifications"}, effective_from=date(2000,1,1), reason="Draft")
    assert template_source("security_account", db=db_session) == default
    content.publish(db_session, owner, row.id, reason="Publish")
    assert template_source("security_account", db=db_session).subject == "Updated"

def test_test_send_only_to_actor(db_session, owner):
    row = content.draft(db_session, owner, kind="email_template", key="security_account", body={"subject":"Test", "headline":"Hello", "lines":["Body"], "link_path":"/notifications"}, effective_from=NOW.date(), reason="Draft")
    provider = Mock()
    content.test_send(db_session, owner, row.id, provider=provider)
    assert provider.send_email.call_args.args[0] == owner.email

def test_support_cannot_write(db_session, owner):
    owner.role = "support"
    with pytest.raises(PermissionError):
        content.draft(db_session, owner, kind="tutorial", key="intro", body={}, effective_from=NOW.date(), reason="No")

def test_public_banner_contract(db_session, owner):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.site_banner import router
    from app.db.session import get_db
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as client:
        assert client.get("/site-banner").json() is None
        banners.set_banner(db_session, owner, text="Notice", tone="info", starts_at=datetime(2000,1,1,tzinfo=timezone.utc), reason="Notice")
        assert client.get("/site-banner").json() == {"text":"Notice", "tone":"info"}

def test_email_log_masks_recipient(db_session):
    from app.models.user import User
    user = User(phone_number="+919000000009", email="rahul@example.test", created_at=NOW)
    db_session.add(user)
    db_session.flush()
    from app.models.notifications import NotificationKind, NotificationDelivery
    kind = NotificationKind(key="test", label="Test", channels=["email"], default_on={}, can_turn_off=True, email_mode="immediate", template_key="test", sort_order=1)
    db_session.add(kind)
    db_session.flush()
    db_session.add(NotificationDelivery(kind="test", channel="email", status="sent", dedupe_key="test", account_id=user.id, to_masked="r***@e***.test", created_at=NOW))
    db_session.flush()
    assert email_admin.log(db_session, cursor=None)[0].to_masked == "r•••@example.test"

def test_admin_routers_exist():
    from app.api.admin import email, content as content_api
    assert email.router.routes
    assert content_api.router.routes


def test_feedback_endpoint_records_one_bounce_and_suppression(db_session, monkeypatch):
    import json
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.notifications import router
    from app.db.session import get_db
    from app.models.notifications import NotificationKind, NotificationDelivery, EmailSuppression
    db_session.add(NotificationKind(key="test", label="Test", channels=["email"], default_on={}, can_turn_off=True, email_mode="immediate", template_key="test", sort_order=1))
    db_session.flush()
    db_session.add(NotificationDelivery(kind="test", channel="email", status="sent", dedupe_key="feedback", provider_id="ses-1"))
    db_session.commit()
    monkeypatch.setattr("app.api.notifications.verify_sns_message", lambda message: None)
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    message = {"Type":"Notification", "Message":json.dumps({"notificationType":"Bounce", "mail":{"messageId":"ses-1"}, "bounce":{"timestamp":NOW.isoformat(), "bounceType":"Permanent", "bouncedRecipients":[{"emailAddress":"rahul@example.test"}]}})}
    with TestClient(app) as client:
        assert client.post("/notifications/ses-feedback", json=message).status_code == 200
        assert client.post("/notifications/ses-feedback", json=message).status_code == 200
    assert db_session.scalar(select(func.count()).select_from(EmailEvent)) == 1
    assert db_session.scalar(select(func.count()).select_from(EmailSuppression)) == 1

def test_email_tiles_decimal_percentage(db_session):
    from app.models.notifications import NotificationKind, NotificationDelivery
    db_session.add(NotificationKind(key="test", label="Test", channels=["email"], default_on={}, can_turn_off=True, email_mode="immediate", template_key="test", sort_order=1))
    db_session.flush()
    for n in range(3):
        db_session.add(NotificationDelivery(kind="test", channel="email", status="sent", dedupe_key=str(n), sent_at=NOW))
    db_session.flush()
    email_admin.record_events(db_session, [FeedbackEvent("ses-1", "bounce", NOW, True)])
    assert email_admin.tiles(db_session, NOW).bounced_pct == "33.3"


