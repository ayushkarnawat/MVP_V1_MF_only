from datetime import date, datetime, timezone

import pytest

from app.models.contacts import EscalationEntry
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.contacts.escalation import email_draft, escalation_route, fund_houses
from app.services.contacts.schemas import ContactIn
from app.services.contacts.service import ContactNotFound, MemberNotYours, create_contact
from app.services.import_.facts import write_fact

NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)


@pytest.fixture
def context(db_session):
    user = User(phone_number="9000000001", created_at=NOW)
    other = User(phone_number="9000000002", created_at=NOW)
    db_session.add_all([user, other])
    db_session.flush()
    members = [HouseholdMember(user_id=owner.id, name=name, created_at=NOW) for owner, name in ((user, "Rahul"), (user, "Priya"), (other, "Other"))]
    db_session.add_all(members)
    db_session.commit()
    for index, (member, source, amc, arn) in enumerate(((members[0], "cas_cams", "Alpha MF", "ARN-112233"), (members[1], "mfcentral_detailed", "Beacon MF", "ARN-112233"), (members[0], "cas_cams", "Other MF", "ARN-445566"), (members[2], "cas_cams", "Private MF", "ARN-112233"))):
        scheme = Scheme(name=f"{amc} Fund", amc_name=amc, sebi_category="Equity")
        db_session.add(scheme)
        db_session.flush()
        folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number=f"SYN-{index}", arn_code=arn)
        db_session.add(folio)
        db_session.flush()
        for fact, value in (("arn", arn), ("registrar", "Example Registrar")):
            write_fact(db_session, folio_id=folio.id, fact=fact, value=value, state="known", reason=None, source=source, as_of=NOW.date(), import_id=None)
    db_session.commit()
    return user, other, *members


def _entry(db, kind, key, name=None, *, status="verified"):
    row = EscalationEntry(kind=kind, ref_key=key, name=name or key, email=f"help@{kind}.example", source_url="https://directory.example/proof", status=status,
                          verified_on=NOW.date() if status != "draft" else None, fetched_value={"email": "candidate@directory.example"})
    db.add(row)
    db.commit()
    return row


def _contact(db, user, **values):
    from app.models.contacts import Contact

    result = create_contact(db, user_id=user.id, data=ContactIn(**values), now=NOW)
    return db.get(Contact, result.id)


def test_escalation_distributor_two_amcs_then_amfi(db_session, context):
    user, *_ = context
    for key in ("Alpha MF", "Beacon MF", "Private MF"):
        _entry(db_session, "amc", key)
    _entry(db_session, "regulator", "amfi", "AMFI")
    contact = _contact(db_session, user, role="mf_distributor", name="Distributor", registration_id="ARN-112233")
    assert [step.name for step in escalation_route(db_session, contact)] == ["Alpha MF", "Beacon MF", "AMFI"]


def test_escalation_uses_verified_values_only(db_session, context):
    user, *_ = context
    draft = _entry(db_session, "bank", "Draft Bank", status="draft")
    changed = _entry(db_session, "bank", "Changed Bank", status="changed")
    for entry, expected in ((draft, []), (changed, [changed.email])):
        contact = _contact(db_session, user, role="bank_rm", name="Karan", firm=entry.name, escalation_id=entry.id)
        steps = escalation_route(db_session, contact)
        assert [step.email for step in steps] == expected
        assert all(step.email != "candidate@directory.example" and step.verified_on is not None for step in steps)


def test_escalation_ria_bank_ca_and_override(db_session, context):
    user, *_ = context
    compliance = _entry(db_session, "exchange", "INA000012345", "Rao Advisory LLP")
    bank = _entry(db_session, "bank", "Example Bank")
    for key, name in (("sebi_scores", "SEBI SCORES"), ("rbi_cms", "RBI CMS"), ("icai", "ICAI")):
        _entry(db_session, "regulator", key, name)
    for values, expected in (
        (dict(role="ria", name="Vikram", registration_id="INA000012345", escalation_id=compliance.id), ["Rao Advisory LLP", "SEBI SCORES"]),
        (dict(role="bank_rm", name="Karan", firm="Example Bank", escalation_id=bank.id), ["Example Bank", "RBI CMS"]),
        (dict(role="ca", name="Anita"), ["ICAI"]),
    ):
        assert [step.name for step in escalation_route(db_session, _contact(db_session, user, **values))] == expected
    overridden = _contact(db_session, user, role="ca", name="Anita", grievance_email="override@advisor.example")
    steps = escalation_route(db_session, overridden)
    assert steps[0].kind == "override" and steps[0].email == "override@advisor.example" and steps[1].name == "ICAI"


def test_email_draft_lists_folios_of_that_arn_only(db_session, context):
    user, other, *_ = context
    contact = _contact(db_session, user, role="mf_distributor", name="Distributor", registration_id="ARN-112233", email="contact@advisor.example")
    draft = email_draft(db_session, user_id=user.id, contact_id=contact.id)
    assert draft.to == "contact@advisor.example" and draft.contact_name == "Distributor"
    assert draft.folios == [("Alpha MF Fund", "SYN-0"), ("Beacon MF Fund", "SYN-1")]
    with pytest.raises(ContactNotFound):
        email_draft(db_session, user_id=other.id, contact_id=contact.id)


def test_fund_houses_for_cas_only_and_mfc_only_members(db_session, context):
    user, _, rahul, priya, foreign = context
    for key in ("Alpha MF", "Beacon MF", "Other MF"):
        _entry(db_session, "amc", key)
    _entry(db_session, "rta", "Example Registrar")
    assert [row.name for row in fund_houses(db_session, user_id=user.id, member_id=priya.id)] == ["Beacon MF", "Example Registrar"]
    assert [row.name for row in fund_houses(db_session, user_id=user.id, member_id=rahul.id)] == ["Alpha MF", "Other MF", "Example Registrar"]
    with pytest.raises(MemberNotYours):
        fund_houses(db_session, user_id=user.id, member_id=foreign.id)


def test_contact_outputs_include_escalation_for_create_list_and_update(db_session, context):
    from app.services.contacts.service import list_contacts, update_contact

    user, *_ = context
    for amc in ("Alpha MF", "Beacon MF", "Private MF"):
        _entry(db_session, "amc", amc)
    _entry(db_session, "regulator", "amfi", "AMFI")
    created = create_contact(db_session, user_id=user.id, data=ContactIn(
        role="mf_distributor", name="Distributor", registration_id="ARN-112233",
    ), now=NOW)
    assert [step.name for step in created.escalation] == ["Alpha MF", "Beacon MF", "AMFI"]
    assert all(step.verified_on == NOW.date() for step in created.escalation)
    listed = list_contacts(db_session, user_id=user.id)
    assert len(listed) == 1 and listed[0].escalation == created.escalation
    updated = update_contact(db_session, user_id=user.id, contact_id=created.id, data=ContactIn(
        role="mf_distributor", name="Distributor", grievance_email="override@advisor.example",
    ), now=NOW)
    assert [step.kind for step in updated.escalation] == ["override", "amc", "amc", "regulator"]
    assert updated.escalation[0].email == "override@advisor.example"
    assert list_contacts(db_session, user_id=user.id)[0].escalation == updated.escalation
