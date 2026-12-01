from datetime import datetime, timedelta, timezone

from app.models.contacts import Contact
from app.models.user import HouseholdMember, User
from app.services.auth.account_deletion import hard_delete_expired_accounts
from app.services.contacts.privacy import delete_for_user, export_for_user
from app.services.contacts.schemas import ContactIn
from app.services.contacts.service import create_contact, delete_contact

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def _account(db, phone):
    user = User(phone_number=phone, created_at=NOW)
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name="Priya", created_at=NOW)
    db.add(member)
    db.commit()
    return user, member


def test_delete_for_user_removes_only_that_account(db_session):
    user, _ = _account(db_session, "9000000001")
    other, _ = _account(db_session, "9000000002")
    for owner in (user, other):
        for name in ("Active", "Removed"):
            contact = create_contact(db_session, user_id=owner.id, data=ContactIn(role="ca", name=name), now=NOW)
            if name == "Removed":
                delete_contact(db_session, user_id=owner.id, contact_id=contact.id, now=NOW)
    delete_for_user(db_session, user.id)
    assert db_session.query(Contact).filter_by(user_id=user.id).count() == 0
    assert db_session.query(Contact).filter_by(user_id=other.id).count() == 2
    db_session.rollback()
    assert db_session.query(Contact).filter_by(user_id=user.id).count() == 2


def test_export_rows_have_fixed_keys(db_session):
    user, member = _account(db_session, "9000000001")
    other, _ = _account(db_session, "9000000002")
    create_contact(db_session, user_id=user.id, data=ContactIn(
        role="ca", name="Anita", household_member_id=member.id, phone="9000000001", email="anita@alpha.example",
    ), now=NOW)
    create_contact(db_session, user_id=other.id, data=ContactIn(role="ca", name="Private"), now=NOW)
    deleted = create_contact(db_session, user_id=user.id, data=ContactIn(role="ca", name="Removed"), now=NOW)
    delete_contact(db_session, user_id=user.id, contact_id=deleted.id, now=NOW)
    rows = export_for_user(db_session, user.id)
    assert len(rows) == 1
    assert set(rows[0]) == {
        "role", "name", "firm", "phone", "whatsapp", "email", "office_address", "registration_id",
        "escalation_id", "grievance_email", "notes", "source", "whatsapp_same_as_phone", "for", "created_at",
    }
    assert rows[0]["for"] == "Priya" and rows[0]["name"] == "Anita"
    assert rows[0]["email"] == "anita@alpha.example" and rows[0]["phone"] == "9000000001"


def test_hard_delete_removes_contacts(db_session):
    user, member = _account(db_session, "9000000001")
    other, _ = _account(db_session, "9000000002")
    for owner, assigned in ((user, member.id), (user, None), (other, None)):
        create_contact(db_session, user_id=owner.id, data=ContactIn(
            role="ca", name="Anita", household_member_id=assigned,
        ), now=NOW)
    user.pending_deletion = True
    user.deletion_scheduled_at = NOW - timedelta(seconds=1)
    db_session.commit()
    assert hard_delete_expired_accounts(db_session, now=NOW) == 1
    assert db_session.query(Contact).filter_by(user_id=user.id).count() == 0
    assert db_session.query(Contact).filter_by(user_id=other.id).count() == 1
