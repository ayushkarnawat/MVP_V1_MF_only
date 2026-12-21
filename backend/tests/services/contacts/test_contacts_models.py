import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.models.contacts import Contact, EscalationEntry, IntermediaryRegister
from app.models.reference import ArnDirectory
from app.models.user import User


def test_contact_defaults_and_nullable_member(db_session):
    user = User(phone_number="9000000001", created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    contact = Contact(user_id=user.id, role="ca", name="Anita Kulkarni")
    db_session.add(contact)
    db_session.commit()
    db_session.expire_all()

    saved = db_session.get(Contact, contact.id)
    assert isinstance(saved.id, uuid.UUID)
    assert saved.household_member_id is None
    assert saved.source == "manual"
    assert saved.created_at is not None and saved.updated_at is not None
    assert saved.deleted_at is None
    assert db_session.get(User, user.id).contact_suggestions_dismissed == []
    columns = Contact.__table__.c
    for field in ("phone", "whatsapp", "email", "grievance_email"):
        assert field not in columns
        assert columns[f"{field}_encrypted"].nullable
        assert columns[f"{field}_hash"].nullable
        assert getattr(saved, f"{field}_encrypted") is None
        assert getattr(saved, f"{field}_hash") is None
    indexes = inspect(db_session.get_bind()).get_indexes("contacts")
    assert any(i["column_names"] == ["user_id", "deleted_at"] for i in indexes)
    assert set(IntermediaryRegister.__table__.primary_key.columns.keys()) == {"reg_no"}
    assert not {"user_id", "household_member_id"} & set(IntermediaryRegister.__table__.c.keys())


def test_escalation_ref_key_unique_per_kind(db_session):
    def entry(kind):
        return EscalationEntry(
            kind=kind, ref_key="Alpha Mutual Fund", name="Alpha Mutual Fund",
            source_url="https://alpha.example/grievance",
        )

    first = entry("amc")
    db_session.add_all([first, entry("rta")])
    db_session.commit()
    assert first.status == "draft"
    assert isinstance(first.id, uuid.UUID)
    db_session.add(entry("amc"))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_old_arn_rows_read_with_null_details(db_session):
    db_session.add(ArnDirectory(arn_code="ARN-112233", distributor_name="Alpha Services"))
    db_session.commit()
    db_session.expire_all()
    row = db_session.get(ArnDirectory, "ARN-112233")
    assert row.distributor_name == "Alpha Services"
    for field in ("address", "city", "pin", "phone", "email", "valid_till", "euin", "details_checked_at"):
        assert getattr(row, field) is None
