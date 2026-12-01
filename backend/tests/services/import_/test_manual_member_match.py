"""PA-8 / D1: a later statement asks before linking a hand-added person.

MF Central cases supply mocked adapter output through SourceRow; they exercise
shared matching, not a live MF Central adapter.
"""

from datetime import date
from decimal import Decimal

import pytest

from app.models.enums import MemberOrigin, Relationship, TransactionType
from app.models.imports import Import, ImportStatus
from app.models.user import HouseholdMember
from app.services.import_.crypto import hash_pan
from app.services.import_.pan_claims import PanMismatchForMemberError, claim_pan_for_member
from app.services.import_.people_resolution import plan_people
from tests.services.import_.test_people_resolution import _member, _person, _user

MANUAL_PAN = "ABCPS1234K"
SELF_PAN = "ABCDE1234K"


def _manual(db, user, name="Asha Sharma", **kwargs):
    return _member(db, user, name, relationship=Relationship.PARENT,
                   origin=MemberOrigin.MANUAL, **kwargs)


def _input_person(source, name="ASHA SHARMA", pan=MANUAL_PAN):
    person = _person("p2", name, pan)
    if source == "mfcentral":
        from app.services.import_.source_rows import SourceRow, normalise_row

        row = normalise_row(SourceRow(
            folio="p21", amc="AMC", scheme_name="Invented Fund", isin=None,
            amfi=None, scheme_type=None, txn_date=date(2026, 11, 30),
            txn_type=TransactionType.PURCHASE, description="Purchase",
            amount=Decimal("100"), units=Decimal("2"), nav=Decimal("50"),
            person_key="p2", route="mfcentral",
        ))
        assert row.route == "mfcentral"
        person.key = row.person_key
        person.folio_keys = [(row.amc, row.folio)]
    return person


@pytest.mark.parametrize("source", ["cas", "mfcentral"])
def test_statement_person_with_pan_asks_about_the_manual_member_by_exact_name(db_session, source):
    user = _user(db_session)
    manual = _manual(db_session, user)
    [plan] = plan_people(db_session, user.id, [_input_person(source)], None)
    assert (plan.status, plan.member_id, plan.matched_by_name) == ("new", None, False)
    assert plan.same_person_member_id == manual.id
    db_session.refresh(manual)
    assert manual.pan_lookup_hash is None and manual.detected_pan_hash is None
    assert db_session.query(HouseholdMember).filter_by(user_id=user.id).count() == 1


def test_a_variant_name_still_asks_instead_of_attaching(db_session):
    user = _user(db_session)
    manual = _manual(db_session, user)
    [plan] = plan_people(db_session, user.id, [_person("p2", "ASHA KUMARI SHARMA", MANUAL_PAN)], None)
    assert (plan.status, plan.member_id, plan.same_person_member_id) == ("new", None, manual.id)


def test_two_manual_members_with_one_name_never_attach(db_session):
    user = _user(db_session)
    _manual(db_session, user)
    _manual(db_session, user)
    [plan] = plan_people(db_session, user.id, [_person("p2", "ASHA SHARMA", MANUAL_PAN)], None)
    assert (plan.status, plan.member_id, plan.same_person_member_id) == ("new", None, None)


def test_a_manual_member_that_already_has_a_pan_is_not_matched_by_name(db_session):
    user = _user(db_session)
    _manual(db_session, user, pan="XYZPS5678L")
    [plan] = plan_people(db_session, user.id, [_person("p2", "ASHA SHARMA", MANUAL_PAN)], None)
    assert (plan.status, plan.member_id, plan.same_person_member_id) == ("new", None, None)


def test_a_name_only_statement_still_attaches_to_the_manual_member(db_session):
    user = _user(db_session)
    manual = _manual(db_session, user)
    [plan] = plan_people(db_session, user.id, [_person("p2", "ASHA SHARMA")], None)
    assert (plan.status, plan.member_id, plan.matched_by_name) == ("existing_member", manual.id, True)
    assert plan.same_person_member_id is None


def test_a_matching_manual_member_on_another_account_is_not_offered(db_session):
    user = _user(db_session)
    _manual(db_session, _user(db_session))
    [plan] = plan_people(db_session, user.id, [_person("p2", "ASHA SHARMA", MANUAL_PAN)], None)
    assert (plan.status, plan.member_id, plan.same_person_member_id) == ("new", None, None)


def test_preselected_manual_member_pan_claim_refuses_a_different_pan(db_session):
    manual = _manual(db_session, _user(db_session))
    assert claim_pan_for_member(db_session, manual, MANUAL_PAN, pending=False) == hash_pan(MANUAL_PAN)
    with pytest.raises(PanMismatchForMemberError):
        claim_pan_for_member(db_session, manual, "XYZPS5678L", pending=False)
    assert manual.pan_lookup_hash == hash_pan(MANUAL_PAN)


@pytest.fixture
def confirmation(tmp_path, monkeypatch):
    from app.services.import_ import file_storage
    from tests.services.import_.test_confirm_people import _confirm, _start

    monkeypatch.setattr(file_storage, "default_file_storage", file_storage.LocalFileStorage(str(tmp_path)))
    return _start, _confirm


def _statement(source, *, pan=MANUAL_PAN):
    from tests.api.import_helpers import family_result

    result = family_result([
        {"name": "ADITI SHARMA", "pan": SELF_PAN},
        {"name": "ASHA SHARMA", "pan": pan},
    ], addressee="ADITI SHARMA")
    if source == "mfcentral":
        from app.services.import_.source_rows import SourceRow, normalise_row

        result.transactions = [normalise_row(SourceRow(
            folio=row.folio, amc=row.amc, scheme_name=row.scheme_name, isin=row.isin,
            amfi=row.amfi, scheme_type=row.scheme_type, txn_date=row.txn_date,
            txn_type=row.txn_type, description=row.description, amount=row.amount,
            units=row.units, nav=row.nav, person_key=row.person_key,
            balance=row.balance, stamp_duty=row.stamp_duty, route="mfcentral",
        )) for row in result.transactions]
    return result


@pytest.mark.parametrize("source", ["cas", "mfcentral"])
def test_confirm_fills_the_pan_only_after_yes_and_creates_no_second_person(db_session, source, confirmation):
    from app.services.import_.service import resolve_same_person

    start, confirm = confirmation
    user = _user(db_session)
    me = _member(db_session, user, "Aditi Sharma", pan=SELF_PAN)
    manual = _manual(db_session, user)
    preview = start(db_session, me, _statement(source))
    [prompt] = preview.same_person_prompts
    assert (prompt.member_id, prompt.kind) == (str(manual.id), "name_only")
    db_session.refresh(manual)
    assert manual.pan_lookup_hash is None and manual.detected_pan_hash is None
    preview = resolve_same_person(db_session, preview.session_id, user.id,
                                  prompt.person_key, prompt.member_id, True)
    db_session.refresh(manual)
    assert manual.pan_lookup_hash is None and manual.detected_pan_hash is None
    assert not preview.same_person_prompts
    confirm(db_session, preview, user.id)
    db_session.refresh(manual)
    assert manual.pan_lookup_hash == hash_pan(MANUAL_PAN)
    assert manual.pan_pending_until is None and manual.origin == MemberOrigin.MANUAL
    assert db_session.query(HouseholdMember).filter_by(user_id=user.id).count() == 2
    assert db_session.query(Import).filter_by(household_member_id=manual.id, status=ImportStatus.CONFIRMED).count() == 1


def test_declining_the_match_keeps_manual_member_unchanged_and_creates_a_separate_person(db_session, confirmation):
    from app.services.import_.service import resolve_same_person

    start, confirm = confirmation
    user = _user(db_session)
    me = _member(db_session, user, "Aditi Sharma", pan=SELF_PAN)
    manual = _manual(db_session, user)
    preview = start(db_session, me, _statement("cas"))
    [prompt] = preview.same_person_prompts
    preview = resolve_same_person(db_session, preview.session_id, user.id,
                                  prompt.person_key, prompt.member_id, False)
    assert not preview.same_person_prompts
    confirm(db_session, preview, user.id)
    db_session.refresh(manual)
    assert manual.pan_lookup_hash is None and manual.detected_pan_hash is None
    assert manual.name == "Asha Sharma" and manual.origin == MemberOrigin.MANUAL
    assert db_session.query(HouseholdMember).filter_by(user_id=user.id).count() == 3
    assert db_session.query(Import).filter_by(household_member_id=manual.id, status=ImportStatus.CONFIRMED).count() == 0
    assert db_session.query(HouseholdMember).filter_by(user_id=user.id, pan_lookup_hash=hash_pan(MANUAL_PAN)).one().id != manual.id


def test_add_data_for_preselected_manual_member_saves_pan_at_confirm_only(db_session, confirmation):
    start, confirm = confirmation
    user = _user(db_session)
    _member(db_session, user, "Aditi Sharma", pan=SELF_PAN)
    manual = _manual(db_session, user)
    preview = start(db_session, manual, _statement("cas"))
    db_session.refresh(manual)
    assert manual.pan_lookup_hash is None and manual.detected_pan_hash is None
    confirm(db_session, preview, user.id)
    db_session.refresh(manual)
    assert manual.pan_lookup_hash == hash_pan(MANUAL_PAN)
    assert manual.origin == MemberOrigin.MANUAL
    assert db_session.query(HouseholdMember).filter_by(user_id=user.id).count() == 2
