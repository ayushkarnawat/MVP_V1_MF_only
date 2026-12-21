from datetime import datetime, timezone

import pytest

from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import hash_pan
from app.services.vault.matching import match_owner
from app.services.vault.reading import Reading


def reading(**kw):
    return Reading(doc_class="soa", issuer="CAMS", folio_numbers=kw.get("folios", ()), pan_hash=kw.get("pan"),
                   pan_masked=None, investor_name=None, scheme_hint=None, period_from=None, period_to=None, pages=1, locked=False)


@pytest.fixture
def households(db_session):
    now = datetime.now(timezone.utc)
    users = [User(phone_number=f"+91910000003{i}", created_at=now) for i in range(2)]
    db_session.add_all(users)
    db_session.flush()
    members = [HouseholdMember(user_id=users[0].id, name=name, created_at=now, pan_lookup_hash=hash_pan(pan))
               for name, pan in (("Rahul", "ABCDE1234F"), ("Priya", "BCDEF2345G"), ("Asha", "CDEFG3456H"))]
    members.append(HouseholdMember(user_id=users[1].id, name="Other Invented", created_at=now, pan_lookup_hash=hash_pan("DEFGH4567J")))
    db_session.add_all(members)
    scheme = Scheme(amfi_code="invented001", name="Alpha Flexi Cap", amc_name="Alpha", sebi_category="Flexi Cap")
    db_session.add(scheme)
    db_session.flush()
    folios = [Folio(household_member_id=m.id, scheme_id=scheme.id, folio_number=f"12345678 / {90+i}") for i, m in enumerate(members)]
    db_session.add_all(folios)
    db_session.flush()
    return users, members, folios


def test_match_pan_then_folio_cas_mfc_mixed(db_session, households):
    users, members, folios = households
    for i, member in enumerate(members[:3]):
        matched = match_owner(db_session, user_id=users[0].id, reading=reading(pan=member.pan_lookup_hash, folios=(f"12345678/{90+i}",)))
        assert (matched.member_id, matched.folio_id, matched.scheme_id, matched.via) == (member.id, folios[i].id, folios[i].scheme_id, "pan")
        fallback = match_owner(db_session, user_id=users[0].id, reading=reading(folios=(f"12345678/{90+i}",)))
        assert (fallback.member_id, fallback.folio_id, fallback.via) == (member.id, folios[i].id, "folio")


def test_other_family_pan_never_matches(db_session, households):
    users, members, _ = households
    matched = match_owner(db_session, user_id=users[0].id, reading=reading(pan=members[3].pan_lookup_hash, folios=("12345678/93",)))
    assert matched.member_id is None and matched.via == "none"


def test_pan_wins_conflicting_folio_and_ambiguous_folios_need_owner(db_session, households):
    users, members, _ = households
    matched = match_owner(db_session, user_id=users[0].id, reading=reading(pan=members[0].pan_lookup_hash, folios=("12345678/91",)))
    assert matched.member_id == members[0].id and matched.folio_id is None
    ambiguous = match_owner(db_session, user_id=users[0].id, reading=reading(folios=("12345678/90", "12345678/91")))
    assert ambiguous.member_id is None


def test_detected_hash_is_matched_within_family(db_session, households):
    users, members, _ = households
    digest = members[0].pan_lookup_hash
    members[0].pan_lookup_hash = None
    members[0].detected_pan_hash = digest
    members[0].detected_pan_encrypted = "invented ciphertext"
    db_session.flush()
    assert match_owner(db_session, user_id=users[0].id, reading=reading(pan=digest)).member_id == members[0].id
