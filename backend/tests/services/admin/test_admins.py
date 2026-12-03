from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminSession, AdminUser
from app.models.app_settings import AppSetting
from app.models.user import User
from app.services.admin import admins, session
from app.services.admin.audit import verify_chain
from app.services.settings import clear_settings_cache


@pytest.fixture
def db():
    clear_settings_cache()
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminSession.__table__, AdminAuditLog.__table__,
                                            AppSetting.__table__, User.__table__])
    with Session(engine) as db:
        yield db
    engine.dispose()
    clear_settings_cache()


@pytest.fixture
def owner(db):
    actor = AdminUser(email="invented.owner@example.test", name="Invented Owner", role="owner", status="active")
    db.add(actor)
    db.commit()
    return actor


@pytest.fixture(autouse=True)
def sent(monkeypatch):
    messages = []

    class Provider:
        def send_email(self, to, subject, body, html_body=None):
            messages.append((to, subject, body))

    monkeypatch.setattr(admins, "get_email_provider", lambda: Provider())
    return messages


def invite(db, owner, **kwargs):
    values = dict(email="invented.ops@example.test", name="Invented Ops", role="ops", reason="Test invitation")
    values.update(kwargs)
    return admins.invite_admin(db, owner, **values)


def test_adding_admin_emails_every_active_owner_and_audits(db, owner, sent):
    second = AdminUser(email="invented.second@example.test", name="Second Owner", role="owner", status="active")
    db.add(second)
    db.commit()
    added = invite(db, owner)
    assert added.role == "ops" and added.status == "invited" and added.invited_by == owner.id
    assert {message[0] for message in sent} == {owner.email, second.email}
    assert all("ops" in message[1] for message in sent)
    audit = db.scalar(select(AdminAuditLog))
    assert audit.action == "admins.invite" and audit.before is None and audit.after["role"] == "ops"
    assert verify_chain(db).ok


def test_owner_cannot_change_own_role_deactivate_or_reset(db, owner):
    for operation in (lambda: admins.change_role(db, owner, owner.id, "ops", reason="Test"),
                      lambda: admins.deactivate_admin(db, owner, owner.id, reason="Test"),
                      lambda: admins.reset_second_factor(db, owner, owner.id, reason="Test")):
        with pytest.raises(admins.AdminError) as error:
            operation()
        assert error.value.status_code == 403
    assert owner.role == "owner" and owner.status == "active"
    assert db.scalars(select(AdminAuditLog)).all() == []


@pytest.mark.parametrize("reason", ["", "  "])
def test_every_action_needs_reason(db, owner, reason):
    with pytest.raises(admins.AdminError):
        invite(db, owner, reason=reason)
    assert len(db.scalars(select(AdminUser)).all()) == 1


def test_change_role_notifies_owners_and_deactivation_revokes_sessions(db, owner, sent):
    target = invite(db, owner)
    target.status = "active"
    db.commit()
    now = datetime.now(timezone.utc)
    pending, token = session.start_pending(db, target, ip="192.0.2.7", user_agent="Test", now=now)
    active = session.promote(db, pending, "active", now=now)
    db.commit()
    sent.clear()
    changed = admins.change_role(db, owner, target.id, "support", reason="Test role change")
    assert changed.role == "support" and len(sent) == 1 and "support" in sent[0][1]
    admins.deactivate_admin(db, owner, target.id, reason="Test deactivation")
    assert target.status == "deactivated" and target.deactivated_at is not None
    assert session.resolve(db, active, now=now, touch=False) is None
    actions = [row.action for row in db.scalars(select(AdminAuditLog).order_by(AdminAuditLog.id))]
    assert actions == ["admins.invite", "admins.role", "admins.deactivate"]
    assert verify_chain(db).ok


def test_reset_signin_returns_invited_and_ends_sessions(db, owner, sent):
    target = invite(db, owner)
    target.status = "active"
    target.failed_attempts = 4
    now = datetime.now(timezone.utc)
    pending, token = session.start_pending(db, target, ip=None, user_agent=None, now=now)
    db.commit()
    sent.clear()
    admins.reset_second_factor(db, owner, target.id, reason="Test sign-in reset")
    assert target.status == "invited" and target.failed_attempts == 0 and target.locked_until is None
    db.refresh(pending)
    assert pending.ended_at is not None
    assert sent[0][0] == target.email and "email code" in sent[0][2]
    assert verify_chain(db).ok


def test_invite_for_customer_email_creates_no_link_and_email_is_case_insensitive(db, owner):
    customer = User(email="invented.ops@example.test", phone_number="+919800000611", created_at=datetime.now(timezone.utc))
    db.add(customer)
    db.commit()
    added = invite(db, owner, email=" INVENTED.OPS@EXAMPLE.TEST ")
    assert added.email == customer.email and added.id != customer.id
    assert customer.phone_number == "+919800000611"
    with pytest.raises(admins.AdminError) as error:
        invite(db, owner)
    assert error.value.status_code == 409


def test_support_cannot_manage_and_stale_actor_permissions_are_rechecked(db, owner):
    target = invite(db, owner, role="support")
    target.status = "active"
    db.commit()
    with pytest.raises(admins.AdminError) as error:
        invite(db, target, email="another@example.test")
    assert error.value.status_code == 403
    owner.status = "deactivated"
    db.commit()
    with pytest.raises(admins.AdminError) as error:
        invite(db, owner, email="another@example.test")
    assert error.value.status_code == 403


def test_audit_failure_rolls_back_invitation(db, owner, monkeypatch):
    def failed(*args, **kwargs):
        raise RuntimeError("Invented audit failure")

    monkeypatch.setattr(admins, "audit", failed)
    with pytest.raises(RuntimeError):
        invite(db, owner)
    assert db.scalar(select(AdminUser).where(AdminUser.email == "invented.ops@example.test")) is None


def test_role_deactivation_reset_and_session_revoke_require_reason(db, owner):
    target = invite(db, owner)
    pending, token = session.start_pending(db, target, ip=None, user_agent=None, now=datetime.now(timezone.utc))
    db.commit()
    for operation in (lambda: admins.change_role(db, owner, target.id, "support", reason="  "),
                      lambda: admins.deactivate_admin(db, owner, target.id, reason="  "),
                      lambda: admins.reset_second_factor(db, owner, target.id, reason="  "),
                      lambda: admins.revoke_admin_session(db, owner, pending.id, reason="  ")):
        with pytest.raises(admins.AdminError) as error:
            operation()
        assert error.value.status_code == 400
    assert target.role == "ops" and target.status == "invited"
    assert pending.ended_at is None
    assert len(db.scalars(select(AdminAuditLog)).all()) == 1


def test_two_owners_require_independent_approval_for_owner_promotion(db, owner):
    second = AdminUser(email="second@example.test", name="Second", role="owner", status="active")
    db.add(second)
    db.commit()
    target = invite(db, owner)
    target.status = "active"
    db.commit()
    admins.change_role(db, owner, target.id, "owner", reason="Propose owner")
    assert target.role == "ops"
    proposal = db.scalar(select(AdminAuditLog).where(AdminAuditLog.action == "admins.owner_propose"))
    with pytest.raises(admins.AdminError) as error:
        admins.approve_owner(db, owner, proposal.id, reason="Self approve")
    assert error.value.detail == "second_owner_required"
    admins.approve_owner(db, second, proposal.id, reason="Reviewed")
    assert target.role == "owner"
    with pytest.raises(admins.AdminError):
        admins.approve_owner(db, second, proposal.id, reason="Replay")
    assert verify_chain(db).ok


def test_two_owners_cannot_invite_an_immediately_privileged_owner(db, owner):
    second = AdminUser(email="second@example.test", name="Second", role="owner", status="active")
    db.add(second)
    db.commit()
    target = invite(db, owner, role="owner")
    assert target.role != "owner" and target.status == "deactivated"
    proposal = db.scalar(select(AdminAuditLog).where(AdminAuditLog.action == "admins.owner_propose"))
    assert proposal.target == str(target.id)
    admins.approve_owner(db, second, proposal.id, reason="Reviewed invite")
    assert target.role == "owner" and target.status == "invited"


def test_bootstrap_owner_can_grant_owner_in_one_step(db, owner):
    target = invite(db, owner, role="owner")
    assert target.role == "owner"
    target = invite(db, owner, email="promote@example.test")
    admins.change_role(db, owner, target.id, "owner", reason="Bootstrap")
    assert target.role == "owner"
