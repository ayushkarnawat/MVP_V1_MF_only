"""Task 9 (CAS member detection): multi-person Confirm imports in one
transaction (confirm_people.confirm_people_import) and the old single-member
confirm_import adapter."""

from __future__ import annotations

import asyncio
import copy
import json
import threading
import uuid
from dataclasses import replace
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import event
from sqlalchemy.orm import sessionmaker

import app.services.import_.file_storage as file_storage_module
from app.models.enums import (
    MemberNameSource,
    MemberOrigin,
    MemberPanSource,
    NameChangeReason,
    Relationship,
)
from app.models.folio import Folio
from app.models.imports import Import
from app.models.member_history import HouseholdMemberNameChange
from app.models.user import HouseholdMember, User
from app.services.import_ import confirm_people
from app.services.import_.confirm_people import AlreadyImportedError, ConfirmInvalidError, confirm_people_import
from app.services.import_.crypto import encrypt_pan, hash_pan
from app.services.import_.lifecycle_service import SessionExpiredError
from app.services.import_.name_match import NameNotEditableError
from app.services.import_.schemas import PersonConfirmation
from app.services.import_.service import _preview_sessions, confirm_import, start_import_session
from tests.api.import_helpers import SCHEME_NAME, family_result, seed_master_scheme

ADITI_PAN = "ABCDE1234K"
RAMESH_PAN = "BXQPS5678L"
KIRAN_PAN = "DLKMN4321N"


def test_confirming_an_import_closes_the_members_waiting_request(db_session):
    from app.models.enums import ImportStatus
    from app.services.import_.cams_portal import initiate_cams_request

    me = _member(db_session, _user(db_session), "Aditi Sharma", pan=ADITI_PAN)
    waiting, _ = initiate_cams_request(db_session, me.user_id, me.id)
    preview = _start(db_session, me, family_result([{"name": "ADITI SHARMA", "pan": ADITI_PAN}]))
    _confirm(db_session, preview, me.user_id)
    db_session.refresh(waiting)
    assert waiting.status == ImportStatus.EXPIRED


def test_confirm_closes_only_that_members_request(db_session):
    from app.models.enums import ImportStatus
    from app.services.import_.cams_portal import initiate_cams_request

    user = _user(db_session)
    me = _member(db_session, user, "Aditi Sharma", pan=ADITI_PAN)
    parent = _member(db_session, user, "Ramesh Sharma", relationship=Relationship.PARENT, pan=RAMESH_PAN)
    third = _member(db_session, user, "Meera Sharma", relationship=Relationship.PARENT)
    outsider = _member(db_session, _user(db_session), "Kiran Sharma")
    rows = [initiate_cams_request(db_session, m.user_id, m.id)[0] for m in (me, parent, third, outsider)]
    preview = _start(db_session, me, family_result([
        {"name": "ADITI SHARMA", "pan": ADITI_PAN},
        {"name": "RAMESH SHARMA", "pan": RAMESH_PAN},
    ], addressee="ADITI SHARMA"))
    _confirm(db_session, preview, user.id)
    for row in rows:
        db_session.refresh(row)
    assert [r.status for r in rows] == [ImportStatus.EXPIRED, ImportStatus.EXPIRED,
                                       ImportStatus.WAITING_FOR_USER, ImportStatus.WAITING_FOR_USER]


@pytest.fixture(autouse=True)
def isolate_cas_file_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(file_storage_module.default_file_storage, "_base_dir", tmp_path)


def _mocked_client():
    from app.services.import_.enrich import SchemeMatch

    client = AsyncMock()
    client.resolve_scheme.return_value = (SchemeMatch(amfi_code="125497", scheme_name=SCHEME_NAME, confidence=1.0), "confirmed")
    client.get_scheme_category.return_value = "Equity Scheme - Flexi Cap Fund"
    return client


def _user(db) -> User:
    user = User(id=uuid.uuid4(), phone_number=f"+91{uuid.uuid4().int % 10**10:010d}", created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    return user


def _member(db, user, name, *, relationship=Relationship.SELF, pan=None, **kwargs) -> HouseholdMember:
    m = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name=name, relationship=relationship,
                        created_at=datetime.now(timezone.utc), **kwargs)
    if pan:
        m.pan_encrypted = encrypt_pan(pan)
        m.pan_lookup_hash = hash_pan(pan)
        m.pan_source = MemberPanSource.CAS
        m.pan_verified_at = datetime.now(timezone.utc)
    db.add(m)
    db.commit()
    return m


def _start(db, member, parse_result):
    if any(s.isin == "INF123" for s in parse_result.schemes):
        seed_master_scheme(db)
    return asyncio.run(start_import_session(
        db, member.user_id, member, parse_result, "cas.pdf", b"%PDF family",
    ))


def _family(*extra, unassigned=0):
    persons = [
        {"name": "ADITI SHARMA", "pan": ADITI_PAN},
        {"name": "RAMESH SHARMA", "pan": RAMESH_PAN},
        {"name": "MEERA SHARMA", "pan": None},
    ]
    return family_result(persons + list(extra), addressee="ADITI SHARMA", unassigned=unassigned)


def _everyone(preview) -> list[PersonConfirmation]:
    return [PersonConfirmation(person_key=p.person_key) for p in preview.people]


def _confirm(db, preview, user_id, people=None, moved_funds=None):
    return confirm_people_import(db, preview.session_id, user_id, people or _everyone(preview), moved_funds=moved_funds)


def _detected(db, user_id) -> list[HouseholdMember]:
    return (
        db.query(HouseholdMember)
        .filter(HouseholdMember.user_id == user_id, HouseholdMember.origin == MemberOrigin.CAS_DETECTED)
        .order_by(HouseholdMember.name)
        .all()
    )


# ----------------------------------------------------------------- happy path


def test_confirm_family_cas_creates_detected_members_and_grouped_imports(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())

    result = _confirm(db_session, preview, me.user_id)

    detected = _detected(db_session, me.user_id)
    assert [m.name for m in detected] == ["MEERA SHARMA", "RAMESH SHARMA"]
    for m in detected:
        assert m.relationship is None
        assert m.name_source == MemberNameSource.CAS
        assert m.pan_conflict is None
    imports = db_session.query(Import).all()
    assert len(imports) == 3
    assert len({i.upload_group_id for i in imports}) == 1
    assert imports[0].upload_group_id is not None
    assert len({i.file_reference for i in imports}) == 1
    assert imports[0].file_reference == f"{me.user_id}/{imports[0].upload_group_id}.pdf"
    ramesh = next(m for m in detected if m.name == "RAMESH SHARMA")
    assert ramesh.pan_lookup_hash == hash_pan(RAMESH_PAN)  # 2026-10-01: the real PAN, like Self's
    assert ramesh.detected_pan_hash is None
    ramesh_import = next(i for i in imports if i.household_member_id == ramesh.id)
    assert ramesh.detected_from_import_id == ramesh_import.id

    assert len(result.people) == 3
    assert result.upload_group_id == str(imports[0].upload_group_id)
    assert result.people[0].person_key == "p1" and result.people[0].member_id == str(me.id)
    me_import = next(i for i in imports if i.household_member_id == me.id)
    assert result.import_id == str(me_import.id)
    assert result.added == 3 and result.skipped == 0
    assert db_session.query(Folio).filter_by(household_member_id=ramesh.id).count() == 1

    db_session.refresh(me)
    assert me.pan_lookup_hash == hash_pan(ADITI_PAN)
    assert me.pan_pending_until is None
    assert me.pan_source == MemberPanSource.CAS
    assert me.pan_verified_at is not None
    assert preview.session_id not in _preview_sessions


def test_confirm_name_only_person_has_no_detected_pan(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())

    _confirm(db_session, preview, me.user_id)

    meera = next(m for m in _detected(db_session, me.user_id) if m.name == "MEERA SHARMA")
    assert meera.detected_pan_encrypted is None
    assert meera.detected_pan_hash is None
    assert meera.pan_lookup_hash is None and meera.pan_source is None


# ------------------------------------------------------ Review Focus 1 / F5


def test_confirm_twice_is_410_and_writes_nothing_more(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())
    _confirm(db_session, preview, me.user_id)
    members_before = db_session.query(HouseholdMember).count()

    with pytest.raises(SessionExpiredError):
        _confirm(db_session, preview, me.user_id)

    assert db_session.query(Import).count() == 3
    assert db_session.query(HouseholdMember).count() == members_before


def test_concurrent_second_confirm_is_410_while_first_is_running(db_session, monkeypatch):
    # F5: the session is claimed atomically at the start of confirm, so a
    # double-press that arrives while the first confirm is still writing sees
    # no session (410) instead of writing a second set of members/imports.
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())
    people = _everyone(preview)
    entered, release = threading.Event(), threading.Event()
    real = confirm_people._write_person_rows

    def slow_write(*args, **kwargs):
        entered.set()
        assert release.wait(10)
        return real(*args, **kwargs)

    monkeypatch.setattr(confirm_people, "_write_person_rows", slow_write)
    errors: list[BaseException] = []

    def first():
        try:
            confirm_people_import(db_session, preview.session_id, me.user_id, people)
        except BaseException as exc:  # pragma: no cover - surfaced below
            errors.append(exc)

    t = threading.Thread(target=first)
    t.start()
    assert entered.wait(10)
    other_db = sessionmaker(autoflush=False, bind=db_session.get_bind())()
    try:
        with pytest.raises(SessionExpiredError):
            confirm_people_import(other_db, preview.session_id, me.user_id, people)
    finally:
        other_db.close()
        release.set()
        t.join(10)

    assert errors == []
    assert db_session.query(Import).count() == 3
    assert len({i.upload_group_id for i in db_session.query(Import).all()}) == 1


# ---------------------------------------------------------- Review Focus 2


def test_parallel_session_confirm_attaches_to_existing_detected_member(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    two = family_result([
        {"name": "ADITI SHARMA", "pan": ADITI_PAN},
        {"name": "RAMESH SHARMA", "pan": RAMESH_PAN},
    ], addressee="ADITI SHARMA")
    first = _start(db_session, me, two)
    extended = copy.deepcopy(two)
    template = next(t for t in extended.transactions if t.person_key == "p2")
    extended.transactions.append(replace(template, txn_date=date(2024, 2, 1)))
    next(s for s in extended.schemes if s.person_key == "p2").transaction_count += 1
    second = _start(db_session, me, extended)
    assert next(p for p in second.people if p.person_key == "p2").status == "new"

    _confirm(db_session, first, me.user_id)
    result = _confirm(db_session, second, me.user_id)

    rameshes = [m for m in _detected(db_session, me.user_id) if m.name == "RAMESH SHARMA"]
    assert len(rameshes) == 1
    ramesh_result = next(p for p in result.people if p.person_key == "p2")
    assert ramesh_result.member_id == str(rameshes[0].id)
    assert result.added == 1 and result.skipped == 2


def test_parallel_session_identical_statement_is_already_imported(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    two = family_result([
        {"name": "ADITI SHARMA", "pan": ADITI_PAN},
        {"name": "RAMESH SHARMA", "pan": RAMESH_PAN},
    ], addressee="ADITI SHARMA")
    first = _start(db_session, me, two)
    second = _start(db_session, me, two)
    _confirm(db_session, first, me.user_id)

    with pytest.raises(AlreadyImportedError):
        _confirm(db_session, second, me.user_id)

    rameshes = [m for m in _detected(db_session, me.user_id) if m.name == "RAMESH SHARMA"]
    assert len(rameshes) == 1


def test_statement_with_schemes_but_no_transactions_is_not_already_imported(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma", pan=ADITI_PAN)
    statement = family_result([{"name": "ADITI SHARMA", "pan": ADITI_PAN}])
    statement.transactions = []
    statement.schemes[0].transaction_count = 0
    result = _confirm(db_session, _start(db_session, me, statement), me.user_id)
    assert result.added == 0
    assert db_session.query(Import).count() == 1


def test_all_rows_exist_looks_up_scheme_and_folio_once_per_key(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma", pan=ADITI_PAN)
    statement = family_result([{"name": "ADITI SHARMA", "pan": ADITI_PAN}])
    statement.transactions.append(replace(statement.transactions[0], txn_date=date(2024, 2, 1)))
    statement.schemes[0].transaction_count = 2
    _confirm(db_session, _start(db_session, me, statement), me.user_id)
    preview = _start(db_session, me, statement)
    session = _preview_sessions[preview.session_id]
    keys = list(session["key_to_temp"])
    queries = []

    def capture(conn, cursor, sql, parameters, context, executemany):
        queries.append(sql.lower())

    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", capture)
    try:
        assert confirm_people._all_rows_exist(
            db_session, [SimpleNamespace(member_id=me.id, scheme_keys=keys)],
            confirm_people._transactions_by_scheme(statement.transactions),
            session["scheme_previews"], session["key_to_temp"], {},
        )
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    assert sum("from schemes" in sql for sql in queries) == 1
    assert sum("from folios" in sql for sql in queries) == 1


# ------------------------------------------------------------------- names


def _add_data_session(db, stored_name, statement_name, *, member_kwargs=None):
    """Self has a permanent PAN (not a first upload); Ramesh is a
    member with a permanent PAN; the statement names Ramesh differently."""
    user = _user(db)
    me = _member(db, user, "Aditi Sharma", pan=ADITI_PAN)
    ramesh = _member(db, user, stored_name, relationship=Relationship.PARENT, pan=RAMESH_PAN, **(member_kwargs or {}))
    pr = family_result([
        {"name": "ADITI SHARMA", "pan": ADITI_PAN},
        {"name": statement_name, "pan": RAMESH_PAN},
    ], addressee="ADITI SHARMA")
    return me, ramesh, _start(db, me, pr)


# 2026-10-01 (QB/QE): a USER_ENTERED name is always replaced by the CAS name,
# so the variant/ask/I9 rules below are only reachable for a CAS-sourced name.
_CAS_NAMED = {"name_source": MemberNameSource.CAS}


def test_confirm_applies_update_notice_and_logs_name_change(db_session):
    me, ramesh, preview = _add_data_session(db_session, "Ramesh Sharma", "RAMESH KUMAR SHARMA", member_kwargs=_CAS_NAMED)
    assert [n.kind for n in preview.name_notices] == ["update"]

    _confirm(db_session, preview, me.user_id)

    db_session.refresh(ramesh)
    assert ramesh.name == "RAMESH KUMAR SHARMA"
    assert ramesh.name_source == MemberNameSource.CAS
    assert ramesh.name_updated_at is not None
    change = db_session.query(HouseholdMemberNameChange).one()
    assert (change.old_name, change.new_name, change.reason) == (
        "Ramesh Sharma", "RAMESH KUMAR SHARMA", NameChangeReason.CAS_VARIANT,
    )
    ramesh_import = db_session.query(Import).filter_by(household_member_id=ramesh.id).one()
    assert change.import_id == ramesh_import.id


def test_confirm_keeps_longer_stored_name(db_session):
    # I9: the statement has fewer tokens -- keep ours, even when the client
    # echoes the displayed statement name back as `name`.
    me, ramesh, preview = _add_data_session(db_session, "Ramesh Kumar Sharma", "RAMESH SHARMA", member_kwargs=_CAS_NAMED)

    _confirm(db_session, preview, me.user_id, [
        PersonConfirmation(person_key="p1"),
        PersonConfirmation(person_key="p2", name="RAMESH SHARMA"),
    ])

    db_session.refresh(ramesh)
    assert ramesh.name == "Ramesh Kumar Sharma"
    assert db_session.query(HouseholdMemberNameChange).count() == 0


def test_confirm_ask_renames_only_when_accepted(db_session):
    me, ramesh, preview = _add_data_session(db_session, "Priya Sharma", "PRIYA KARNAWAT", member_kwargs=_CAS_NAMED)
    assert [n.kind for n in preview.name_notices] == ["ask"]

    _confirm(db_session, preview, me.user_id, [
        PersonConfirmation(person_key="p1"),
        PersonConfirmation(person_key="p2", accept_name_update=True),
    ])

    db_session.refresh(ramesh)
    assert ramesh.name == "PRIYA KARNAWAT"
    assert db_session.query(HouseholdMemberNameChange).one().reason == NameChangeReason.USER_CORRECTED_TO_CAS


def test_confirm_ask_not_accepted_keeps_name(db_session):
    me, ramesh, preview = _add_data_session(db_session, "Priya Sharma", "PRIYA KARNAWAT", member_kwargs=_CAS_NAMED)

    _confirm(db_session, preview, me.user_id)

    db_session.refresh(ramesh)
    assert ramesh.name == "Priya Sharma"
    assert db_session.query(HouseholdMemberNameChange).count() == 0


_USER_EDITED = {"name_source": MemberNameSource.USER_EDITED}


def test_confirm_user_edited_name_mismatch_kept_unless_accepted(db_session):
    me, ramesh, preview = _add_data_session(db_session, "Ramesh Sharma", "SURESH PATEL", member_kwargs=_USER_EDITED)
    assert [n.kind for n in preview.name_notices] == ["ask"]

    _confirm(db_session, preview, me.user_id)
    db_session.refresh(ramesh)
    assert ramesh.name == "Ramesh Sharma"
    assert ramesh.name_source == MemberNameSource.USER_EDITED
    assert db_session.query(HouseholdMemberNameChange).count() == 0


def test_confirm_user_edited_name_mismatch_accepted_takes_cas_name(db_session):
    me, ramesh, preview = _add_data_session(db_session, "Ramesh Sharma", "SURESH PATEL", member_kwargs=_USER_EDITED)
    _confirm(db_session, preview, me.user_id, [
        PersonConfirmation(person_key="p1"),
        PersonConfirmation(person_key="p2", accept_name_update=True),
    ])
    db_session.refresh(ramesh)
    assert ramesh.name == "SURESH PATEL"
    assert ramesh.name_source == MemberNameSource.CAS


def test_confirm_user_edited_name_longer_variant_updates(db_session):
    me, ramesh, preview = _add_data_session(db_session, "Ramesh Sharma", "RAMESH KUMAR SHARMA", member_kwargs=_USER_EDITED)
    assert [n.kind for n in preview.name_notices] == ["update"]

    _confirm(db_session, preview, me.user_id)

    db_session.refresh(ramesh)
    assert ramesh.name == "RAMESH KUMAR SHARMA"
    assert ramesh.name_source == MemberNameSource.CAS
    change = db_session.query(HouseholdMemberNameChange).filter_by(household_member_id=ramesh.id).one()
    assert change.reason == NameChangeReason.CAS_VARIANT


def test_confirm_popup_name_edit_of_a_cas_named_member_is_refused(db_session):
    # 2026-10-01: names come from the CAS; only U9 needs_name people may be
    # typed (QB). Was F32's "rename logged as user_edit".
    me, ramesh, preview = _add_data_session(db_session, "Ramesh Sharma", "RAMESH SHARMA", member_kwargs=_CAS_NAMED)

    with pytest.raises(NameNotEditableError) as e:
        _confirm(db_session, preview, me.user_id, [
            PersonConfirmation(person_key="p1"),
            PersonConfirmation(person_key="p2", name="Ramesh K. Sharma"),
        ])

    assert e.value.code == "name_not_editable"
    db_session.refresh(ramesh)
    assert ramesh.name == "Ramesh Sharma"
    assert db_session.query(HouseholdMemberNameChange).count() == 0
    assert preview.session_id in _preview_sessions  # C1: can be confirmed again


def test_confirm_new_person_edited_name_is_refused(db_session):
    # 2026-10-01: a new person the statement names keeps the CAS name (was
    # F32's "edited name on a new person is user_entered").
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())

    with pytest.raises(NameNotEditableError):
        _confirm(db_session, preview, me.user_id, [
            PersonConfirmation(person_key="p1"),
            PersonConfirmation(person_key="p2", name="Ramesh K Sharma"),
            PersonConfirmation(person_key="p3"),
        ])

    assert _detected(db_session, me.user_id) == []  # rolled back
    assert db_session.query(HouseholdMemberNameChange).count() == 0


def test_confirm_recased_name_echo_is_not_an_edit(db_session):
    # A re-cased echo of the statement name is not a user edit (new or existing).
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())

    _confirm(db_session, preview, me.user_id, [
        PersonConfirmation(person_key="p1", name="aditi sharma"),
        PersonConfirmation(person_key="p2", name="Ramesh Sharma"),
        PersonConfirmation(person_key="p3"),
    ])

    ramesh = next(m for m in _detected(db_session, me.user_id) if m.pan_lookup_hash == hash_pan(RAMESH_PAN))
    assert ramesh.name_source == MemberNameSource.CAS
    db_session.refresh(me)
    assert me.name == "Aditi Sharma"
    assert db_session.query(HouseholdMemberNameChange).count() == 0


# ------------------------------------------------------------------- moves


def test_confirm_moved_fund_lands_on_target_person(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family(unassigned=2))
    moved, stays = preview.unassigned_temp_ids
    moved_folio = next(s.folio for s in preview.schemes if s.temp_id == moved)
    stays_folio = next(s.folio for s in preview.schemes if s.temp_id == stays)

    result = _confirm(db_session, preview, me.user_id, moved_funds={moved: "p2"})

    ramesh = next(m for m in _detected(db_session, me.user_id) if m.name == "RAMESH SHARMA")
    assert db_session.query(Folio).filter_by(folio_number=moved_folio).one().household_member_id == ramesh.id
    # U10: an unassigned fund nobody moved defaults to Me.
    assert db_session.query(Folio).filter_by(folio_number=stays_folio).one().household_member_id == me.id
    assert next(p for p in result.people if p.person_key == "p2").added == 2


def test_confirm_existing_member_whose_funds_all_moved_gets_no_empty_import(db_session):
    from app.models.imports import Import

    me = _member(db_session, _user(db_session), "Aditi Sharma")
    persons = [
        {"name": "ADITI SHARMA", "pan": ADITI_PAN, "funds": 0},
        {"name": "RAMESH SHARMA", "pan": RAMESH_PAN},
    ]
    preview = _start(db_session, me, family_result(persons, addressee="ADITI SHARMA", unassigned=1))
    (moved,) = preview.unassigned_temp_ids

    _confirm(db_session, preview, me.user_id, moved_funds={moved: "p2"})

    # Me has no fund left: no 0-transaction Import row in her history.
    assert db_session.query(Import).filter_by(household_member_id=me.id).count() == 0
    assert db_session.query(Import).count() == 1


def test_confirm_rejects_moving_a_pan_matched_fund(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())
    ramesh_fund = next(s.temp_id for s in preview.schemes if s.person_key == "p2")

    with pytest.raises(ConfirmInvalidError):
        _confirm(db_session, preview, me.user_id, moved_funds={ramesh_fund: "p1"})
    assert preview.session_id in _preview_sessions


# ------------------------------------------------------------ C1 / F14


def test_confirm_rolls_back_everything_on_failure(db_session, monkeypatch):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())
    real = confirm_people._write_person_rows
    calls = {"n": 0}

    def fail_on_second(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("boom")
        return real(*args, **kwargs)

    monkeypatch.setattr(confirm_people, "_write_person_rows", fail_on_second)
    with pytest.raises(RuntimeError):
        _confirm(db_session, preview, me.user_id)

    from tests.services.import_.test_import_service import _assert_only_preview_remains
    _assert_only_preview_remains(db_session, preview)
    assert _detected(db_session, me.user_id) == []
    assert db_session.query(Folio).count() == 0
    assert preview.session_id in _preview_sessions  # C1: Try again works
    db_session.refresh(me)
    assert me.pan_pending_until is not None  # the claim finalisation rolled back too

    monkeypatch.setattr(confirm_people, "_write_person_rows", real)
    result = _confirm(db_session, preview, me.user_id)
    assert len(result.people) == 3
    assert db_session.query(Import).count() == 3


def test_confirm_finalises_claims_even_if_a_claim_rolls_back(db_session, monkeypatch):
    # F14: confirm_pan_claim's lost-race path does a full db.rollback(); a
    # claim finalised before it must not be silently left pending.
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())
    real = confirm_people.confirm_pan_claim
    state = {"rolled": False}

    def claim_then_rollback(db, member, pan):
        real(db, member, pan)
        if not state["rolled"]:
            state["rolled"] = True
            db.rollback()

    monkeypatch.setattr(confirm_people, "confirm_pan_claim", claim_then_rollback)
    _confirm(db_session, preview, me.user_id)

    db_session.refresh(me)
    assert me.pan_pending_until is None
    assert me.pan_source == MemberPanSource.CAS
    assert db_session.query(Import).count() == 3


# ------------------------------------------------------------- raw output


def test_confirm_raw_parser_output_has_only_that_persons_folios_and_no_pan(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    pr = _family()
    raw = {
        "investor_info": {"name": "ADITI SHARMA"},
        "folios": [
            # A raw PAN planted on purpose: confirm must null every folio PAN
            # even if an upstream redaction ever regresses.
            {"folio": s.folio, "amc": s.amc, "PAN": RAMESH_PAN, "schemes": [{"scheme": s.name, "isin": s.isin, "transactions": []}]}
            for s in pr.schemes
        ],
    }
    preview = _start(db_session, me, replace(pr, raw_json=json.dumps(raw)))

    _confirm(db_session, preview, me.user_id)

    ramesh = next(m for m in _detected(db_session, me.user_id) if m.name == "RAMESH SHARMA")
    out = db_session.query(Import).filter_by(household_member_id=ramesh.id).one().raw_parser_output
    ramesh_folio = next(s.folio for s in pr.schemes if s.person_key == "p2")
    assert [f["folio"] for f in out["folios"]] == [ramesh_folio]
    for imp in db_session.query(Import).all():
        dumped = json.dumps(imp.raw_parser_output)
        assert RAMESH_PAN not in dumped and ADITI_PAN not in dumped


# --------------------------------------------------------- old body (F12)


def test_confirm_old_single_member_body_still_works(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, family_result([{"name": "ADITI SHARMA", "pan": ADITI_PAN}]))

    result = confirm_import(db_session, preview.session_id, me.id, scheme_confirmations=[], user_id=me.user_id)

    assert result.added == 1
    assert [p.member_id for p in result.people] == [str(me.id)]
    assert db_session.query(Import).one().household_member_id == me.id


def test_confirm_old_body_for_multi_person_file_is_invalid(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())

    with pytest.raises(ConfirmInvalidError):
        confirm_import(db_session, preview.session_id, me.id, scheme_confirmations=[], user_id=me.user_id)
    from tests.services.import_.test_import_service import _assert_only_preview_remains
    _assert_only_preview_remains(db_session, preview)
    assert preview.session_id in _preview_sessions


# -------------------------------------------------------------- validation


def test_confirm_placeholder_without_name_is_invalid(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    pr = family_result([
        {"name": "ADITI SHARMA", "pan": ADITI_PAN},
        {"name": None, "pan": RAMESH_PAN, "needs_name": True},
    ], addressee="ADITI SHARMA")
    preview = _start(db_session, me, pr)

    with pytest.raises(ConfirmInvalidError):
        _confirm(db_session, preview, me.user_id)

    result = _confirm(db_session, preview, me.user_id, [
        PersonConfirmation(person_key="p1"), PersonConfirmation(person_key="p2", name="Ramesh Sharma"),
    ])
    assert len(result.people) == 2
    ramesh = _detected(db_session, me.user_id)[0]
    assert ramesh.name == "Ramesh Sharma"
    assert ramesh.name_source == MemberNameSource.USER_ENTERED


def test_confirm_unknown_person_key_is_invalid(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())

    with pytest.raises(ConfirmInvalidError):
        _confirm(db_session, preview, me.user_id, _everyone(preview) + [PersonConfirmation(person_key="p9")])
    from tests.services.import_.test_import_service import _assert_only_preview_remains
    _assert_only_preview_remains(db_session, preview)


# ------------------------------------------------------- other account (U8)


def _kiran_elsewhere(db):
    other = _user(db)
    _member(db, other, "Kiran Sharma", pan=KIRAN_PAN)


def test_confirm_excluded_other_account_person_is_not_imported(db_session):
    _kiran_elsewhere(db_session)
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    pr = family_result([
        {"name": "ADITI SHARMA", "pan": ADITI_PAN},
        {"name": "KIRAN SHARMA", "pan": KIRAN_PAN},
    ], addressee="ADITI SHARMA")
    preview = _start(db_session, me, pr)

    result = _confirm(db_session, preview, me.user_id, [
        PersonConfirmation(person_key="p1"), PersonConfirmation(person_key="p2", include=False),
    ])

    assert _detected(db_session, me.user_id) == []
    assert [p.person_key for p in result.people] == ["p1"]
    assert db_session.query(Import).count() == 1


# ------------------------------------------- resolve routes share the F5 lock


def test_concurrent_resolve_name_logs_one_name_change(db_session, monkeypatch):
    from app.services.import_ import service
    from app.services.import_.service import ImportPromptError, resolve_name

    me = _member(db_session, _user(db_session), "Ayush Karnawat")
    with pytest.raises(ImportPromptError) as prompt:
        _start(db_session, me, family_result([{"name": "ROHAN MEHTA", "pan": ADITI_PAN}]))
    sid = prompt.value.session_id
    entered, release = threading.Event(), threading.Event()
    real = service.validate_person_name
    first_call = {"done": False}

    def slow_validate(name):
        if not first_call["done"]:
            first_call["done"] = True
            entered.set()
            assert release.wait(10)
        return real(name)

    monkeypatch.setattr(service, "validate_person_name", slow_validate)
    factory = sessionmaker(autoflush=False, bind=db_session.get_bind())
    results: list[object] = []

    def press():
        db = factory()
        try:
            results.append(resolve_name(db, sid, me.user_id, "Rohan Mehta"))
        except BaseException as exc:  # pragma: no cover - surfaced below
            results.append(exc)
        finally:
            db.close()

    t1 = threading.Thread(target=press)
    t1.start()
    assert entered.wait(10)
    t2 = threading.Thread(target=press)
    t2.start()
    t2.join(0.5)
    release.set()
    t1.join(10)
    t2.join(10)

    assert all(not isinstance(r, BaseException) for r in results), results
    assert db_session.query(HouseholdMemberNameChange).count() == 1



# ------------------------------------------------------- review fixes


class _CountingStorage:
    def __init__(self):
        self.saved: list[str] = []
        self.deleted: list[str] = []

    def save(self, key, data):
        self.saved.append(key)
        return key

    def read(self, reference):  # pragma: no cover
        raise FileNotFoundError(reference)

    def delete(self, reference):
        self.deleted.append(reference)


def test_failed_commit_deletes_the_stored_group_file(db_session, monkeypatch):
    storage = _CountingStorage()
    monkeypatch.setattr(file_storage_module, "default_file_storage", storage)
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())
    real_commit = db_session.commit

    def failing_commit():
        raise RuntimeError("commit failed")

    monkeypatch.setattr(db_session, "commit", failing_commit)
    with pytest.raises(RuntimeError):
        _confirm(db_session, preview, me.user_id)

    assert len(storage.saved) == 1
    assert storage.deleted == storage.saved  # no orphaned group file
    assert preview.session_id in _preview_sessions

    monkeypatch.setattr(db_session, "commit", real_commit)
    _confirm(db_session, preview, me.user_id)
    assert len(storage.saved) == 2 and storage.deleted == storage.saved[:1]


def test_confirm_raises_when_pan_claims_never_settle(db_session, monkeypatch):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())
    real = confirm_people.confirm_pan_claim

    def always_rolls_back(db, member, pan):
        real(db, member, pan)
        db.rollback()

    monkeypatch.setattr(confirm_people, "confirm_pan_claim", always_rolls_back)
    with pytest.raises(RuntimeError):
        _confirm(db_session, preview, me.user_id)

    from tests.services.import_.test_import_service import _assert_only_preview_remains
    _assert_only_preview_remains(db_session, preview)
    assert preview.session_id in _preview_sessions


def test_confirm_makes_u4_switched_member_pan_verified(db_session):
    from app.services.import_.service import ImportPromptError, resolve_pan

    user = _user(db_session)
    me = _member(db_session, user, "Aditi Sharma", pan=ADITI_PAN)
    ramesh = _member(db_session, user, "Ramesh Sharma", relationship=Relationship.PARENT)
    ramesh.pan_encrypted = encrypt_pan("BXQPS1111T")
    ramesh.pan_lookup_hash = hash_pan("BXQPS1111T")
    ramesh.pan_source = MemberPanSource.USER_ENTERED
    db_session.commit()
    with pytest.raises(ImportPromptError) as prompt:
        _start(db_session, ramesh, family_result([{"name": "RAMESH SHARMA", "pan": RAMESH_PAN}]))
    assert prompt.value.code == "member_pan_mismatch"
    preview = resolve_pan(db_session, prompt.value.session_id, me.user_id)

    _confirm(db_session, preview, me.user_id)

    db_session.refresh(ramesh)
    assert ramesh.pan_lookup_hash == hash_pan(RAMESH_PAN)
    assert ramesh.pan_pending_until is None
    assert ramesh.pan_source == MemberPanSource.CAS
    assert ramesh.pan_verified_at is not None


def test_post_commit_failure_keeps_file_and_does_not_reinsert_session(db_session, monkeypatch):
    storage = _CountingStorage()
    monkeypatch.setattr(file_storage_module, "default_file_storage", storage)
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    preview = _start(db_session, me, _family())

    def boom(*args, **kwargs):
        raise RuntimeError("after commit")

    monkeypatch.setattr(confirm_people, "ImportConfirmResponse", boom)
    with pytest.raises(RuntimeError):
        _confirm(db_session, preview, me.user_id)

    assert db_session.query(Import).count() == 3  # committed
    assert storage.deleted == []  # committed rows still reference the file
    assert preview.session_id not in _preview_sessions  # a second press stays 410


def test_confirm_writes_the_statement_period_on_every_import(db_session):
    """Staging-QA fix 6: imports.statement_from_date/_to_date were never written."""
    from datetime import date

    me = _member(db_session, _user(db_session), "Aditi Sharma")
    parsed = _family()
    parsed.statement_from, parsed.statement_to = date(2025, 4, 1), date(2025, 9, 30)
    preview = _start(db_session, me, parsed)

    _confirm(db_session, preview, me.user_id)

    imports = db_session.query(Import).all()
    assert imports and all(
        (i.statement_from_date, i.statement_to_date) == (date(2025, 4, 1), date(2025, 9, 30)) for i in imports
    )


def test_confirm_reclassifies_name_only_person_by_exact_name(db_session):
    """Staging-QA fix 5A: a same-named member created after this review was
    built (another tab's confirm) is attached at Confirm, not duplicated."""
    from app.services.import_.confirm_people import _resolve_member
    from app.services.import_.people import ParsedPerson
    from app.services.import_.people_resolution import PersonPlan

    user = _user(db_session)
    person = ParsedPerson(key="p3", pan=None, pan_masked=None, name="Kavita Shanbhag", name_source="holder_line",
                          needs_name=False, folio_keys=[("Tata Mutual Fund", "12705694/27")], matched_by_name=[])
    plan = PersonPlan("p3", "new", None, "Kavita Shanbhag", "none", None, None)
    kavita = _member(db_session, user, "Kavita Shanbhag", relationship=None, origin=MemberOrigin.CAS_DETECTED)
    work = _resolve_member(db_session, user.id, person, plan, PersonConfirmation(person_key="p3"), [])
    assert work.member_id == kavita.id


# ------------------------- 2026-10-01 member profile completion: no lock, real PAN


def test_confirm_creates_detected_member_with_real_pan_and_no_lock(db_session):
    from app.services.import_.crypto import decrypt_pan

    me = _member(db_session, _user(db_session), "Aditi Sharma")
    two = family_result([
        {"name": "ADITI SHARMA", "pan": ADITI_PAN},
        {"name": "RAMESH SHARMA", "pan": RAMESH_PAN},
    ], addressee="ADITI SHARMA")
    preview = _start(db_session, me, two)

    _confirm(db_session, preview, me.user_id)

    [ramesh] = _detected(db_session, me.user_id)
    assert ramesh.origin == MemberOrigin.CAS_DETECTED
    assert ramesh.relationship is None
    assert decrypt_pan(ramesh.pan_encrypted) == RAMESH_PAN
    assert ramesh.pan_lookup_hash == hash_pan(RAMESH_PAN)
    assert ramesh.pan_source == MemberPanSource.CAS
    assert ramesh.pan_conflict is None


def test_confirm_other_account_person_gets_pan_conflict(db_session):
    from app.models.enums import MemberPanConflict
    from app.services.import_.crypto import decrypt_pan

    _kiran_elsewhere(db_session)
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    pr = family_result([
        {"name": "ADITI SHARMA", "pan": ADITI_PAN},
        {"name": "KIRAN SHARMA", "pan": KIRAN_PAN},
    ], addressee="ADITI SHARMA")
    preview = _start(db_session, me, pr)

    result = _confirm(db_session, preview, me.user_id, [
        PersonConfirmation(person_key="p1"), PersonConfirmation(person_key="p2", include=True),
    ])

    assert len(result.people) == 2
    [kiran] = _detected(db_session, me.user_id)
    assert kiran.pan_lookup_hash is None
    assert kiran.pan_conflict == MemberPanConflict.OTHER_ACCOUNT
    assert kiran.detected_pan_hash == hash_pan(KIRAN_PAN)
    assert decrypt_pan(kiran.detected_pan_encrypted) == KIRAN_PAN


def test_confirm_same_person_link_writes_real_pan(db_session):
    """5B, decision A: "Yes, same person" for a name-only member writes no PAN
    at upload; Confirm saves it in pan_encrypted / pan_lookup_hash."""
    from app.services.import_.service import resolve_same_person

    user = _user(db_session)
    me = _member(db_session, user, "Aditi Sharma", pan=ADITI_PAN)
    kavita = _member(db_session, user, "Kavita Sharma", relationship=Relationship.PARENT,
                     origin=MemberOrigin.CAS_DETECTED)
    preview = _start(db_session, me, family_result([
        {"name": "ADITI SHARMA", "pan": ADITI_PAN},
        {"name": "KAVITA SHARMA", "pan": KIRAN_PAN},
    ], addressee="ADITI SHARMA"))
    [sp] = preview.same_person_prompts
    assert sp.member_id == str(kavita.id) and sp.kind == "name_only"

    preview = resolve_same_person(db_session, preview.session_id, user.id, sp.person_key, str(kavita.id), True)
    db_session.refresh(kavita)
    assert kavita.pan_lookup_hash is None  # nothing reserved at upload
    assert kavita.detected_pan_hash is None

    _confirm(db_session, preview, user.id)

    db_session.refresh(kavita)
    assert kavita.pan_lookup_hash == hash_pan(KIRAN_PAN)
    assert kavita.pan_pending_until is None and kavita.pan_source == MemberPanSource.CAS
    assert kavita.pan_conflict is None


from datetime import date
from decimal import Decimal
from unittest.mock import patch

from app.models.enums import CostSource, TransactionOrigin, TransactionType
from app.models.transaction import Transaction


def _solo(*, open_units="0", start, cost="0", rows=()):
    """One person, one fund (folio 1001/1): opening `open_units` at `start`,
    then `rows` = [(date, units)] or [(date, units, balance)] purchases at NAV 50."""
    result = family_result([{"name": "ADITI SHARMA", "pan": ADITI_PAN}])
    scheme, tmpl = result.schemes[0], result.transactions[0]
    scheme.open_units, scheme.valuation_cost = Decimal(open_units), Decimal(cost)
    scheme.valuation_nav = Decimal("50")
    result.statement_from = start
    result.transactions = []
    for d, u, *bal in rows:
        result.transactions.append(replace(
            tmpl, txn_date=d, units=Decimal(u), nav=Decimal("50.0000"), amount=Decimal(u) * 50,
            balance=Decimal(bal[0]) if bal and bal[0] is not None else None,
        ))
    scheme.transaction_count = len(result.transactions)
    # casparser-shaped raw output for this fund, so restore-opening (#5) can
    # read its opening units and CAS cost back from imports.raw_parser_output.
    result.raw_json = json.dumps({"folios": [{"folio": scheme.folio, "amc": scheme.amc, "PAN": None, "schemes": [{
        "scheme": scheme.name, "isin": scheme.isin, "amfi": scheme.amfi, "open": str(open_units),
        "close": str(Decimal(open_units) + sum((Decimal(r[1]) for r in rows), Decimal("0"))),
        "valuation": {"date": "2026-10-05", "nav": "50", "value": "0", "cost": str(cost)},
        "transactions": [],
    }]}]})
    return result


def _upload(db, me, result):
    with patch("app.services.import_.service._fetch_nav_history", new=AsyncMock(return_value=None)):
        preview = _start(db, me, result)
    return _confirm(db, preview, me.user_id)


def _openings(db):
    return db.query(Transaction).filter_by(origin=TransactionOrigin.CAS_OPENING).all()


def test_fund_with_only_opening_balance_is_saved(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    response = _upload(db_session, me, _solo(open_units="7251.691", cost="362584.55", start=date(2016, 1, 1)))
    [row] = _openings(db_session)
    assert row.type == TransactionType.OPENING_BALANCE and row.date == date(2016, 1, 1)
    assert row.units == Decimal("7251.691") and row.cost_source == CostSource.CAS_COST
    assert response.added == 1


def test_opening_rule_skips_when_real_rows_before_start(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(start=date(2006, 1, 1), rows=[(date(2006, 2, 1), "100")]))      # 20-year
    # A new FY row keeps this from being "already imported" (phase 1's rule).
    _upload(db_session, me, _solo(open_units="100", cost="5000", start=date(2026, 4, 1),
                                  rows=[(date(2026, 5, 1), "1")]))                                  # FY
    assert _openings(db_session) == []


def test_opening_rule_longer_statement_replaces_and_removes(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(open_units="100", cost="5000", start=date(2026, 4, 1)))          # FY first
    assert len(_openings(db_session)) == 1
    _upload(db_session, me, _solo(start=date(2006, 1, 1), rows=[(date(2006, 2, 1), "100")]))      # 20-year, open 0
    assert _openings(db_session) == []


def test_opening_rule_earlier_start_replaces(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(open_units="100", cost="5000", start=date(2026, 4, 1)))
    _upload(db_session, me, _solo(open_units="60", cost="3000", start=date(2016, 1, 1),
                                  rows=[(date(2020, 1, 1), "40")]))
    [row] = _openings(db_session)
    assert row.date == date(2016, 1, 1) and row.units == Decimal("60")


def test_manual_opening_row_is_never_replaced(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(start=date(2026, 4, 1), rows=[(date(2026, 5, 1), "1")]))
    folio = db_session.query(Folio).one()
    imp = db_session.query(Import).one()
    db_session.add(Transaction(id=uuid.uuid4(), folio_id=folio.id, import_id=imp.id, type=TransactionType.OPENING_BALANCE,
                               date=date(2015, 1, 1), amount=Decimal("100"), units=Decimal("10"), nav=Decimal("10"),
                               origin=TransactionOrigin.MANUAL, cost_source=CostSource.MANUAL))
    db_session.commit()
    _upload(db_session, me, _solo(open_units="60", cost="3000", start=date(2016, 1, 1),
                                  rows=[(date(2020, 1, 1), "1")]))
    assert db_session.query(Transaction).filter_by(origin=TransactionOrigin.MANUAL).count() == 1


def test_opening_rule_new_lot_prevents_all_existing_rows_rejection(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(start=date(2006, 1, 1), rows=[(date(2020, 1, 1), "40")]))
    result = _upload(db_session, me, _solo(open_units="60", cost="5000", start=date(2016, 1, 1),
                                         rows=[(date(2020, 1, 1), "40")]))
    assert result.added == 1 and result.skipped == 1
    assert _openings(db_session)[0].units == Decimal("60")


def test_opening_rule_dry_run_replacement_writes_nothing(db_session):
    from app.services.import_.opening_balance import OpeningLot
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(open_units="100", cost="5000", start=date(2026, 4, 1)))
    old = _openings(db_session)[0]
    lot = OpeningLot(Decimal("60"), date(2016, 1, 1), Decimal("50"), Decimal("3000"), CostSource.CAS_COST)
    verdict = confirm_people._apply_opening_rule(db_session, db_session.query(Folio).one(), lot,
                                               lot.start, None, dry_run=True)
    assert verdict == "replaced"
    assert _openings(db_session) == [old]
    assert old.date == date(2026, 4, 1)
    assert not db_session.new and not db_session.dirty and not db_session.deleted


def test_opening_rule_longer_statement_removes_opening_even_when_rows_exist(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(open_units="100", cost="5500", start=date(2016, 1, 1),
                                 rows=[(date(2020, 1, 1), "10")]))
    result = _upload(db_session, me, _solo(start=date(2006, 1, 1), rows=[(date(2020, 1, 1), "10")]))
    assert result.added == 0 and result.skipped == 1
    assert _openings(db_session) == []



def test_opening_rule_reports_removal_when_earlier_history_blocks_replacement(db_session):
    from app.services.import_.confirm_people import _apply_opening_rule
    from app.services.import_.opening_balance import OpeningLot
    from app.services.dashboard.holdings import _process_folio_lots
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(open_units="100", cost="5500", start=date(2026, 4, 1),
                                rows=[(date(2026, 5, 1), "10")]))
    folio = db_session.query(Folio).one()
    imp = db_session.query(Import).one()
    # Seed earlier saved history directly: uploading it would remove the FY
    # opening before the ten-year confirm whose dry run is under test.
    earlier = Transaction(id=uuid.uuid4(), folio_id=folio.id, import_id=imp.id,
        type=TransactionType.PURCHASE, date=date(2010, 1, 1), units=Decimal("100"),
        amount=Decimal("5000"), nav=Decimal("50"), origin=TransactionOrigin.CAS_ROW)
    db_session.add(earlier)
    db_session.commit()
    lot = OpeningLot(Decimal("100"), date(2016, 1, 1), Decimal("50"), Decimal("5000"), CostSource.CAS_COST)
    before = [row.id for row in _openings(db_session)]
    assert _apply_opening_rule(db_session, folio, lot, lot.start, None, dry_run=True) == "removed"
    assert [row.id for row in _openings(db_session)] == before
    assert not db_session.new and not db_session.dirty and not db_session.deleted
    statement = _solo(open_units="100", cost="5500", start=date(2016, 1, 1),
                      rows=[(date(2026, 5, 1), "10")])
    statement.schemes[0].close_units = Decimal("110.000")
    verdicts = []
    def capture(*args, **kwargs):
        verdict = _apply_opening_rule(*args, **kwargs)
        verdicts.append((kwargs.get("dry_run", False), verdict))
        return verdict
    with patch("app.services.import_.confirm_people._apply_opening_rule", side_effect=capture):
        response = _upload(db_session, me, statement)
    assert response.added == 0 and response.skipped == 1
    assert (True, "removed") in verdicts and (False, "removed") in verdicts
    assert _openings(db_session) == []
    assert db_session.get(Transaction, (earlier.id, earlier.date)) is not None
    rows = db_session.query(Transaction).filter_by(folio_id=folio.id).order_by(Transaction.date).all()
    assert _process_folio_lots(rows)[0] == statement.schemes[0].close_units


# ---- Phase 3 (#2): twin same-day rows, balance + occurrence matcher ----


def test_twin_rows_saved_then_reupload_adds_nothing(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    twins = [(date(2021, 1, 5), "131.342", "1092.978"), (date(2021, 1, 5), "131.342", "1224.320")]
    first = _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=twins))
    assert first.added == 2
    assert sorted(t.occurrence for t in db_session.query(Transaction).all()) == [1, 2]
    with pytest.raises(confirm_people.AlreadyImportedError):
        _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=twins))
    assert db_session.query(Transaction).count() == 2


def test_null_balance_row_is_matched_and_healed(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=[(date(2021, 1, 5), "10", None)]))
    assert db_session.query(Transaction).one().balance_units is None
    _upload(db_session, me, _solo(start=date(2021, 1, 1),
                                  rows=[(date(2021, 1, 5), "10", "10"), (date(2021, 2, 5), "10", "20")]))
    rows = db_session.query(Transaction).order_by(Transaction.date).all()
    assert len(rows) == 2 and rows[0].balance_units == Decimal("10.000")


def test_legacy_single_row_plus_twin_upload_adds_only_the_twin(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=[(date(2021, 1, 5), "10", None)]))
    twins = [(date(2021, 1, 5), "10", "10"), (date(2021, 1, 5), "10", "20")]
    assert _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=twins)).added == 1
    assert sorted(t.occurrence for t in db_session.query(Transaction).all()) == [1, 2]


def test_overlapping_lookbacks_add_only_new_rows(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    a = [(date(2021, 1, 5), "10", "10"), (date(2021, 2, 5), "10", "20")]
    b = a + [(date(2021, 3, 5), "10", "30")]
    _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=a))
    assert _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=b)).added == 1


def test_rows_without_balance_are_counted(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    one = [(date(2021, 1, 5), "10")]
    two = one + [(date(2021, 1, 5), "10")]
    _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=one))
    assert _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=two)).added == 1


def test_already_imported_dry_run_fills_no_balances(db_session):
    """Phase 3 review: the dry run behind AlreadyImportedError must not heal
    NULL balances (it writes nothing)."""
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=[(date(2021, 1, 5), "10", None)]))
    with pytest.raises(confirm_people.AlreadyImportedError):
        _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=[(date(2021, 1, 5), "10", "10")]))
    db_session.expire_all()
    assert db_session.query(Transaction).one().balance_units is None


def test_balance_mismatch_on_overlap_warns(db_session):
    """Phase 3 review finding 5 (guard): an overlapping upload whose balances
    don't match the saved ones (with the same date/amount/units/type) is
    inserted, but the confirm response says so."""
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=[(date(2021, 1, 5), "10", "10")]))
    response = _upload(db_session, me, _solo(start=date(2021, 1, 1),
                                             rows=[(date(2021, 1, 5), "10", "11"), (date(2021, 2, 5), "10", "21")]))
    assert any("running balance" in w for w in response.warnings)


# ---- Phase 4 (#4): folio key ----


def test_same_folio_spelled_two_ways_is_one_folio(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    a = _solo(start=date(2021, 1, 1), rows=[(date(2021, 1, 5), "10", "10")])
    a.schemes[0].folio = "1001 / 1"
    a.transactions[0].folio = "1001 / 1"
    _upload(db_session, me, a)
    b = _solo(start=date(2021, 1, 1), rows=[(date(2021, 1, 5), "10", "10"), (date(2021, 2, 5), "10", "20")])
    _upload(db_session, me, b)                    # family_result's own spelling "1001/1"
    assert db_session.query(Folio).count() == 1
    assert db_session.query(Transaction).count() == 2


# ---- Phase 4 (#5): every row in a file is linked to its import ----


def _links_of(db, txn):
    from app.models.transaction_import import TransactionImport
    return {l.import_id for l in db.query(TransactionImport).filter_by(transaction_id=txn.id)}


def test_overlapping_import_links_the_rows_it_contains(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    rows = [(date(2021, 1, 5), "10", "10"), (date(2021, 2, 5), "10", "20")]
    first = _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=rows[:1]))
    second = _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=rows))
    jan = db_session.query(Transaction).filter_by(date=date(2021, 1, 5)).one()
    feb = db_session.query(Transaction).filter_by(date=date(2021, 2, 5)).one()
    assert _links_of(db_session, jan) == {uuid.UUID(first.import_id), uuid.UUID(second.import_id)}
    assert _links_of(db_session, feb) == {uuid.UUID(second.import_id)}


def test_rows_matched_by_count_are_linked(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    one = [(date(2021, 1, 5), "10")]
    first = _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=one))
    second = _upload(db_session, me, _solo(start=date(2021, 1, 1), rows=one + [(date(2021, 3, 5), "5")]))
    jan = db_session.query(Transaction).filter_by(date=date(2021, 1, 5)).one()
    assert _links_of(db_session, jan) == {uuid.UUID(first.import_id), uuid.UUID(second.import_id)}


def test_opening_row_is_linked_to_its_import(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    response = _upload(db_session, me, _solo(open_units="100", cost="5000", start=date(2026, 4, 1)))
    [opening] = _openings(db_session)
    assert _links_of(db_session, opening) == {uuid.UUID(response.import_id)}



def test_closed_fund_is_saved_and_never_blocks(db_session):
    from app.models.reference import Scheme
    from app.models.enums import SchemeSource
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    result = _solo(start=date(2010, 1, 1), rows=[(date(2010, 2, 1), "10")])
    result.schemes[0].isin, result.schemes[0].close_units = "INF999X01ZZ9", Decimal("0")
    result.schemes[0].name, result.schemes[0].amfi = "Unifund Small Cap Fund - Growth", None
    for t in result.transactions:
        t.isin = "INF999X01ZZ9"
    result.transactions.append(replace(result.transactions[0], txn_date=date(2012, 1, 1), txn_type=TransactionType.REDEMPTION))
    response = _upload(db_session, me, result)
    scheme = db_session.query(Scheme).filter_by(isin="INF999X01ZZ9").one()
    assert scheme.amfi_code is None and scheme.source == SchemeSource.CAS_ONLY
    assert scheme.name == "Unifund Small Cap Fund - Growth" and response.added == 2
    with pytest.raises(AlreadyImportedError):
        _upload(db_session, me, result)
    assert db_session.query(Scheme).count() == 1 and db_session.query(Folio).count() == 1


def test_folio_gets_plan_verified_from_identification(db_session):
    from app.models.reference import Scheme
    from app.models.enums import SchemeSource, SchemePlanType, PlanType
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    db_session.add(Scheme(amfi_code="125497", isin="INF123", name=SCHEME_NAME,
                         base_name="HDFC Flexi Cap Fund", plan_type=SchemePlanType.DIRECT,
                         amc_name="HDFC AMC", sebi_category="Equity Scheme - Flexi Cap Fund", source=SchemeSource.AMFI))
    db_session.commit()
    result = _solo(start=date(2024, 1, 1), rows=[(date(2024, 1, 2), "10")])
    result.schemes[0].plan_type = "unclassified"
    _upload(db_session, me, result)
    folio = db_session.query(Folio).one()
    assert folio.plan_type == PlanType.DIRECT and folio.plan_verified is True


@pytest.mark.parametrize("balance", [None, "100"])
def test_matched_purchase_gets_stamp_duty_without_an_insert(db_session, balance):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    statement = _solo(start=date(2025, 1, 1), rows=[(date(2025, 10, 6), "100", balance)])
    _upload(db_session, me, statement)
    saved = db_session.query(Transaction).one()
    assert saved.stamp_duty is None
    incoming = replace(statement.transactions[0], stamp_duty=Decimal("0.25"))
    dry = confirm_people._match_rows(db_session, saved.folio_id, [incoming], dry_run=True)
    assert not dry.inserts and dry.matched == [saved]
    assert saved.stamp_duty is None
    result = confirm_people._match_rows(db_session, saved.folio_id, [incoming])
    assert not result.inserts and result.matched == [saved]
    assert result.matched[0].stamp_duty == Decimal("0.25")
    db_session.commit()
    assert db_session.query(Transaction).count() == 1


def test_fresh_confirm_stores_stamp_duty(db_session):
    me = _member(db_session, _user(db_session), "Aditi Sharma")
    statement = _solo(start=date(2025, 1, 1), rows=[(date(2025, 10, 6), "100")])
    statement.transactions[0].stamp_duty = Decimal("0.25")
    response = _upload(db_session, me, statement)
    assert response.added == 1
    assert db_session.query(Transaction).one().stamp_duty == Decimal("0.25")
