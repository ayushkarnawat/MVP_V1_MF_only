import asyncio
from datetime import date, datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest

from app.models.contacts import Contact
from app.models.reference import ArnDirectory, Scheme
from app.models.enums import ArnStatus
from app.models.folio import Folio
from app.models.user import HouseholdMember, User
from app.services.contacts.schemas import ContactIn
from app.services.contacts.service import ContactNotFound, MemberNotYours, create_contact
from app.services.contacts.suggestions import draft_from_arn, dismiss_suggestions, family_arns, suggestions
from app.services.import_.facts import write_fact

NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)


@pytest.fixture
def family(db_session):
    user = User(phone_number="9000000001", created_at=NOW)
    other = User(phone_number="9000000002", created_at=NOW)
    db_session.add_all([user, other])
    db_session.flush()
    members = [HouseholdMember(user_id=owner.id, name=name, created_at=NOW + timedelta(seconds=i))
               for i, (owner, name) in enumerate(((user, "Rahul"), (user, "Priya"), (user, "Asha"), (other, "Other")))]
    db_session.add_all(members)
    db_session.commit()
    return user, other, *members


def _folio(db, member, arn, *, source=None, number=1, amc="Alpha MF"):
    scheme = Scheme(name=f"{amc} Fund {number}", amc_name=amc, sebi_category="Equity")
    db.add(scheme)
    db.flush()
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number=f"SYN-{number}", arn_code=arn)
    db.add(folio)
    db.flush()
    if source:
        write_fact(db, folio_id=folio.id, fact="arn", value=arn, state="known", reason=None, source=source, as_of=NOW.date(), import_id=None)
    db.commit()
    return folio


def test_suggestions_cas_only_mfc_only_mixed_and_legacy(db_session, family):
    user, _, rahul, priya, asha, foreign = family
    for index in (1, 2):
        _folio(db_session, rahul, "ARN-112233", source="cas_cams", number=index)
        _folio(db_session, priya, "ARN-112233", source="mfcentral_detailed", number=index + 2, amc="Beacon MF")
    mixed = _folio(db_session, asha, "ARN-990011", number=5)
    write_fact(db_session, folio_id=mixed.id, fact="arn", value="ARN-990011", state="known", reason=None, source="cas_cams", as_of=date(2026, 11, 1), import_id=None)
    write_fact(db_session, folio_id=mixed.id, fact="arn", value="ARN-445566", state="known", reason=None, source="mfcentral_detailed", as_of=NOW.date(), import_id=None)
    _folio(db_session, rahul, "ARN-778899", number=6)
    _folio(db_session, foreign, "ARN-999999", source="cas_cams", number=7)
    db_session.commit()
    with patch("app.services.contacts.suggestions.resolve_arn_details", new=AsyncMock(return_value=(None, "unavailable"))):
        result = asyncio.run(suggestions(db_session, user_id=user.id, member_id=None))
    assert [row.arn for row in result] == ["ARN-112233", "ARN-445566", "ARN-778899"]
    assert result[0].fund_count == 4 and result[0].member_names == ["Rahul", "Priya"]
    assert set(family_arns(db_session, user_id=user.id)) == {"ARN-112233", "ARN-445566", "ARN-778899"}


def test_saved_and_dismissed_arns_are_not_suggested(db_session, family):
    user, _, rahul, *_ = family
    for number, arn in enumerate(("ARN-112233", "ARN-445566", "ARN-778899")):
        _folio(db_session, rahul, arn, number=number)
    create_contact(db_session, user_id=user.id, data=ContactIn(role="mf_distributor", name="Saved", registration_id="112233"), now=NOW)
    dismiss_suggestions(db_session, user_id=user.id, arns=["445566", "ARN-445566"])
    db_session.commit()
    with patch("app.services.contacts.suggestions.resolve_arn_details", new=AsyncMock(return_value=(None, "not_found"))):
        result = asyncio.run(suggestions(db_session, user_id=user.id, member_id=None))
    assert [row.arn for row in result] == ["ARN-778899"]
    assert user.contact_suggestions_dismissed == ["ARN-445566"]


def test_member_scope_suggests_only_that_members_arns(db_session, family):
    user, _, rahul, priya, _, foreign = family
    _folio(db_session, rahul, "ARN-112233")
    _folio(db_session, priya, "ARN-445566")
    assert set(family_arns(db_session, user_id=user.id, member_ids=[priya.id])) == {"ARN-445566"}
    with pytest.raises(MemberNotYours):
        family_arns(db_session, user_id=user.id, member_ids=[foreign.id])


def test_unknown_fact_does_not_revive_legacy_arn(db_session, family):
    user, _, rahul, *_ = family
    folio = _folio(db_session, rahul, "ARN-112233")
    write_fact(db_session, folio_id=folio.id, fact="arn", value=None, state="unknown", reason="not_provided", source="mfcentral_summary", as_of=NOW.date(), import_id=None)
    assert family_arns(db_session, user_id=user.id) == {}


def test_amfi_unavailable_keeps_the_arn(db_session, family):
    user, _, rahul, *_ = family
    _folio(db_session, rahul, "ARN-112233")
    with patch("app.services.contacts.suggestions.resolve_arn_details", new=AsyncMock(return_value=(None, "unavailable"))):
        result = asyncio.run(suggestions(db_session, user_id=user.id, member_id=None))
        draft = asyncio.run(draft_from_arn(db_session, user_id=user.id, arn="112233"))
    assert result[0].arn == draft.registration_id == "ARN-112233" and result[0].amfi == draft.amfi == "unavailable"
    assert db_session.query(Contact).count() == 0


def test_draft_populates_verified_lookup_fields_without_saving(db_session, family):
    user, _, rahul, *_ = family
    _folio(db_session, rahul, "ARN-112233")
    row = ArnDirectory(arn_code="ARN-112233", distributor_name="Alpha Services", status=ArnStatus.ACTIVE, phone="9000000001", email="info@alpha.example")
    with patch("app.services.contacts.suggestions.resolve_arn_details", new=AsyncMock(return_value=(row, "found"))):
        draft = asyncio.run(draft_from_arn(db_session, user_id=user.id, arn="112233"))
    assert draft.name == "Alpha Services" and draft.phone == "9000000001" and draft.whatsapp == "919000000001"
    assert draft.field_sources["email"] == "amfi" and draft.field_sources["whatsapp"] == "auto"
    assert db_session.query(Contact).count() == 0
    with pytest.raises(ContactNotFound):
        asyncio.run(draft_from_arn(db_session, user_id=user.id, arn="ARN-999999"))
