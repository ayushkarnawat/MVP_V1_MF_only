import hashlib
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models.contacts import Contact, EscalationEntry, IntermediaryRegister
from app.models.enums import ArnStatus, MemberOrigin
from app.models.folio import Folio
from app.models.reference import ArnDirectory, Scheme
from app.models.user import HouseholdMember, User
from app.services.contacts.schemas import ContactIn
from app.services.contacts.service import (
    ContactNotFound, MemberNotYours, create_contact, delete_contact, link_target,
    link_targets, list_contacts, update_contact,
)
from app.services.dashboard.member_merge import merge_member_into

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


@pytest.fixture
def family(db_session):
    user = User(phone_number="9000000001", created_at=NOW)
    other = User(phone_number="9000000002", created_at=NOW)
    db_session.add_all([user, other])
    db_session.flush()
    members = [HouseholdMember(user_id=owner.id, name=name, created_at=NOW) for owner, name in (
        (user, "Priya"), (user, "Asha"), (other, "Rahul"),
    )]
    db_session.add_all(members)
    db_session.commit()
    return user, other, *members


def test_create_and_list_family_and_member_scope(db_session, family):
    user, _, priya, asha, _ = family
    for name, member in (("Vikram Rao", priya), ("Anita Kulkarni", None), ("Sunita Joshi", asha)):
        create_contact(db_session, user_id=user.id, data=ContactIn(
            role="ca", name=name, household_member_id=member.id if member else None,
        ), now=NOW)
    assert len(list_contacts(db_session, user_id=user.id, member_id=None)) == 3
    rows = list_contacts(db_session, user_id=user.id, member_id=priya.id)
    assert [row.name for row in rows] == ["Anita Kulkarni", "Vikram Rao"]
    assert [row.member_name for row in rows] == [None, "Priya"]
    assert rows[0].escalation == []


def test_for_member_of_another_user_is_422(db_session, family):
    user, _, _, _, foreign = family
    with pytest.raises(MemberNotYours) as error:
        create_contact(db_session, user_id=user.id, data=ContactIn(
            role="ca", name="Anita", household_member_id=foreign.id,
        ), now=NOW)
    assert error.value.status_code == 422
    assert db_session.query(Contact).count() == 0
    with pytest.raises(MemberNotYours):
        list_contacts(db_session, user_id=user.id, member_id=foreign.id)


def test_other_users_contact_is_404(db_session, family):
    user, other, *_ = family
    contact = create_contact(db_session, user_id=other.id, data=ContactIn(role="ca", name="Private"), now=NOW)
    for operation in (
        lambda: update_contact(db_session, user_id=user.id, contact_id=contact.id, data=ContactIn(role="ca", name="Changed"), now=NOW),
        lambda: delete_contact(db_session, user_id=user.id, contact_id=contact.id, now=NOW),
    ):
        with pytest.raises(ContactNotFound) as error:
            operation()
        assert error.value.status_code == 404
    assert list_contacts(db_session, user_id=user.id, member_id=None) == []
    assert link_target(db_session, user_id=user.id, contact_id=contact.id) is None
    assert link_target(db_session, user_id=user.id, contact_id=uuid.uuid4()) is None


def test_soft_delete_hides_and_link_target_says_removed(db_session, family):
    user, *_ = family
    contact = create_contact(db_session, user_id=user.id, data=ContactIn(role="ca", name="Anita"), now=NOW)
    delete_contact(db_session, user_id=user.id, contact_id=contact.id, now=NOW + timedelta(days=1))
    assert list_contacts(db_session, user_id=user.id, member_id=None) == []
    assert link_targets(db_session, user_id=user.id, q="Anita") == []
    target = link_target(db_session, user_id=user.id, contact_id=contact.id)
    assert target.removed is True and target.name == "Anita"
    with pytest.raises(ContactNotFound):
        update_contact(db_session, user_id=user.id, contact_id=contact.id, data=ContactIn(role="ca", name="Changed"), now=NOW)


def test_format_warning_never_blocks(db_session, family):
    user, *_ = family
    contact = create_contact(db_session, user_id=user.id, data=ContactIn(
        role="ria", name="Vikram", registration_id="ina12",
    ), now=NOW)
    assert contact.format_warning is True
    assert contact.registration_id == "INA12"
    db_session.add(IntermediaryRegister(reg_no="INA12", kind="ria", name="Vikram", synced_at=NOW))
    db_session.commit()
    assert list_contacts(db_session, user_id=user.id, member_id=None)[0].format_warning is False


@pytest.mark.parametrize(("same", "phone", "whatsapp", "expected"), [
    (True, "+91 90000 00001", None, "919000000001"),
    (False, "+91 90000 00001", "919000000002", "919000000002"),
    (True, "020 2567 1234", None, None),
])
def test_whatsapp_same_as_phone(db_session, family, same, phone, whatsapp, expected):
    user, *_ = family
    result = create_contact(db_session, user_id=user.id, data=ContactIn(
        role="ca", name="Anita", phone=phone, whatsapp=whatsapp, whatsapp_same_as_phone=same,
    ), now=NOW)
    assert result.whatsapp == expected
    assert result.field_sources["whatsapp"] == ("auto" if same and expected else "you")


def test_sensitive_values_are_encrypted_and_hashes_compare_normalised_values(db_session, family):
    user, *_ = family
    values = dict(phone="+91 90000 00001", email="Contact@alpha.example", grievance_email="help@alpha.example")
    first = create_contact(db_session, user_id=user.id, data=ContactIn(role="ca", name="Anita", **values), now=NOW)
    second = create_contact(db_session, user_id=user.id, data=ContactIn(
        role="ca", name="Sunita", phone="9000000001", email="contact@alpha.example",
    ), now=NOW)
    db_session.expire_all()
    a, b = (db_session.get(Contact, contact.id) for contact in (first, second))
    for field, raw in {**values, "whatsapp": "919000000001"}.items():
        cipher = db_session.scalar(select(getattr(Contact, f"{field}_encrypted")).where(Contact.id == first.id))
        digest = getattr(a, f"{field}_hash")
        assert cipher and raw not in cipher and len(digest) == 64
        assert digest != hashlib.sha256(raw.encode()).hexdigest()
    assert a.phone_hash == b.phone_hash and a.email_hash == b.email_hash
    assert a.phone_encrypted != b.phone_encrypted
    read = list_contacts(db_session, user_id=user.id, member_id=None)[0]
    assert read.phone == values["phone"] and read.email == values["email"]
    assert not any("encrypted" in key or "hash" in key for key in read.model_dump())


def test_update_changes_member_and_sensitive_values_and_rejects_foreign_member(db_session, family):
    user, _, priya, asha, foreign = family
    first = create_contact(db_session, user_id=user.id, data=ContactIn(
        role="ca", name="Anita", household_member_id=priya.id, phone="9000000001", email="old@alpha.example",
    ), now=NOW)
    with pytest.raises(MemberNotYours):
        update_contact(db_session, user_id=user.id, contact_id=first.id, data=ContactIn(
            role="ca", name="Changed", household_member_id=foreign.id,
        ), now=NOW)
    result = update_contact(db_session, user_id=user.id, contact_id=first.id, data=ContactIn(
        role="ca", name="Anita Updated", household_member_id=asha.id, phone="9000000002", email=None,
    ), now=NOW + timedelta(days=1))
    assert result.member_name == "Asha" and result.phone == "9000000002"
    assert result.whatsapp == "919000000002" and result.email is None
    row = db_session.get(Contact, first.id)
    assert row.email_encrypted is None and row.email_hash is None
    assert result.updated_at.replace(tzinfo=timezone.utc) == NOW + timedelta(days=1)
    assert result.created_at.replace(tzinfo=timezone.utc) == NOW


def test_field_sources_are_computed_from_matching_reference_values(db_session, family):
    user, *_ = family
    db_session.add_all([
        ArnDirectory(arn_code="ARN-112233", distributor_name="Alpha Services", status=ArnStatus.ACTIVE,
                     phone="9000000001", email="contact@alpha.example", address="Office 4"),
        IntermediaryRegister(reg_no="INA000012345", kind="ria", name="Vikram", email="info@ria.example", synced_at=NOW),
    ])
    verified = EscalationEntry(kind="bank", ref_key="Example Bank", name="Example Bank", phone="9000000003",
                               status="verified", verified_on=date(2026, 11, 1), source_url="https://bank.example/help")
    draft = EscalationEntry(kind="bank", ref_key="Draft Bank", name="Draft Bank", phone="9000000004",
                            source_url="https://draft.example/help")
    db_session.add_all([verified, draft])
    db_session.commit()
    amfi = create_contact(db_session, user_id=user.id, data=ContactIn(
        role="mf_distributor", name="Alpha Services", registration_id="112233", phone="+91 90000 00001",
        email="contact@alpha.example", office_address="Office 4",
    ), now=NOW)
    assert amfi.field_sources["name"] == amfi.field_sources["email"] == amfi.field_sources["phone"] == "amfi"
    assert amfi.field_sources["registration_id"] == amfi.field_sources["office_address"] == "amfi"
    sebi = create_contact(db_session, user_id=user.id, data=ContactIn(
        role="ria", name="Typed Name", registration_id="INA000012345", email="info@ria.example", source="sebi",
    ), now=NOW)
    assert sebi.field_sources["email"] == "sebi" and sebi.field_sources["name"] == "you"
    for entry, expected in ((verified, "directory"), (draft, "you")):
        result = create_contact(db_session, user_id=user.id, data=ContactIn(
            role="bank_rm", name="Karan", firm=entry.name, phone=entry.phone, escalation_id=entry.id,
        ), now=NOW)
        assert result.field_sources["phone"] == result.field_sources["firm"] == expected


def test_from_statement_is_scoped_to_the_owner(db_session, family):
    user, _, priya, _, foreign = family
    scheme = Scheme(name="Alpha Fund", amc_name="Alpha MF", sebi_category="Equity")
    db_session.add(scheme)
    db_session.flush()
    db_session.add(Folio(household_member_id=foreign.id, scheme_id=scheme.id, folio_number="SYN-1", arn_code="ARN-112233"))
    db_session.commit()
    result = create_contact(db_session, user_id=user.id, data=ContactIn(
        role="mf_distributor", name="Alpha", registration_id="ARN-112233",
    ), now=NOW)
    assert result.from_statement is False
    db_session.add(Folio(household_member_id=priya.id, scheme_id=scheme.id, folio_number="SYN-2", arn_code="ARN-112233"))
    db_session.commit()
    assert list_contacts(db_session, user_id=user.id, member_id=None)[0].from_statement is True


def test_link_targets_search_is_literal_scoped_and_limited(db_session, family):
    user, other, *_ = family
    for owner, name in ((user, "Anita"), (user, "Sunita"), (other, "Private")):
        create_contact(db_session, user_id=owner.id, data=ContactIn(role="ca", name=name, firm="Example Firm"), now=NOW)
    rows = link_targets(db_session, user_id=user.id, q="EXAMPLE", limit=1)
    assert len(rows) == 1 and rows[0].name == "Anita" and rows[0].removed is False
    assert set(rows[0].model_dump()) == {"id", "name", "role", "firm", "removed"}
    assert link_targets(db_session, user_id=user.id, q="%") == []
    assert link_targets(db_session, user_id=user.id, q="", limit=0) == []


def test_merge_moves_contacts(db_session, family):
    user, _, target, source, _ = family
    source.origin = MemberOrigin.CAS_DETECTED
    db_session.commit()
    contact = create_contact(db_session, user_id=user.id, data=ContactIn(
        role="ca", name="Anita", household_member_id=source.id, email="contact@alpha.example",
    ), now=NOW)
    deleted = create_contact(db_session, user_id=user.id, data=ContactIn(
        role="ca", name="Removed", household_member_id=source.id,
    ), now=NOW)
    delete_contact(db_session, user_id=user.id, contact_id=deleted.id, now=NOW)
    merge_member_into(db_session, user.id, source.id, target.id)
    db_session.expire_all()
    assert db_session.get(HouseholdMember, source.id) is None
    assert db_session.get(Contact, contact.id).household_member_id == target.id
    assert db_session.get(Contact, deleted.id).household_member_id == target.id
    assert list_contacts(db_session, user_id=user.id, member_id=target.id)[0].email == "contact@alpha.example"
