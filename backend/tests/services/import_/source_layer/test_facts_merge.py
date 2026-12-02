"""Per-fact dates, richness, privacy and deletion rollback."""

import json
import uuid
from datetime import date, datetime, timezone

import pytest

from app.models.enums import ImportStatus
from app.models.folio import Folio
from app.models.folio_fact import FolioFact
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import hash_text
from app.services.import_.facts import write_fact, read_facts, fact_history, rollback_import_facts


@pytest.fixture
def context(db_session):
    now = datetime.now(timezone.utc)
    user = User(id=uuid.uuid4(), phone_number="+919000000104", created_at=now)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name="Rahul", created_at=now)
    scheme = Scheme(id=uuid.uuid4(), name="Alpha Fund", amc_name="Alpha Mutual Fund", sebi_category="Equity")
    db_session.add_all([member, scheme])
    db_session.flush()
    folio = Folio(id=uuid.uuid4(), household_member_id=member.id, scheme_id=scheme.id, folio_number="1001/1")
    imports = [Import(id=uuid.uuid4(), household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
               for _ in range(3)]
    db_session.add_all([folio, *imports])
    db_session.commit()
    return folio, imports


def write(db, context, *, fact="kyc", value="ok", source="cas_cams", day=1, state="known", reason=None, index=0):
    folio, imports = context
    return write_fact(db, folio_id=folio.id, fact=fact, value=value, state=state, reason=reason,
                      source=source, as_of=date(2026, 11, day), import_id=imports[index].id)


def read(db, context, fact="kyc"):
    return read_facts(db, [context[0].id])[context[0].id][fact]


def test_newest_wins_whatever_the_source(db_session, context):
    write(db_session, context, source="mfcentral_detailed")
    write(db_session, context, value="not_ok", day=28)
    assert read(db_session, context).value == "not_ok"


def test_same_date_richer_source_wins_for_kyc(db_session, context):
    write(db_session, context)
    write(db_session, context, value="not_ok", source="mfcentral_detailed")
    assert read(db_session, context).value == "not_ok"


@pytest.mark.parametrize("cas_first", [True, False])
def test_same_date_cas_wins_for_nominee_names(db_session, context, cas_first):
    values = [("cas_cams", {"registered": True, "names": ["Priya"]}),
              ("mfcentral_detailed", {"registered": True, "names": None})]
    for source, value in values if cas_first else reversed(values):
        write(db_session, context, fact="nominee", value=value, source=source)
    assert read(db_session, context, "nominee").value == {"registered": True, "names": ["Priya"]}


def test_older_as_of_and_equal_rank_never_overwrite(db_session, context):
    write(db_session, context, day=28)
    write(db_session, context, value="not_ok", source="mfcentral_detailed", day=1)
    write(db_session, context, value="not_ok", source="cas_kfintech", day=28)
    assert read(db_session, context).value == "ok"


def test_unknown_never_overwrites_known(db_session, context):
    write(db_session, context, fact="email", value="rahul@example.com")
    write(db_session, context, fact="email", value=None, state="unknown", reason="not_in_source", day=28)
    assert read(db_session, context, "email").value == "rahul@example.com"


def test_older_known_fact_fills_unknown_and_rollback_restores_placeholder(db_session, context):
    from app.services.import_.facts import FactDraft, brings_new_fact

    write(db_session, context, value=None, state="unknown", reason="not_in_source", day=28)
    draft = FactDraft("kyc", "ok", "known", None)
    assert brings_new_fact(db_session, folio_id=context[0].id, draft=draft,
                           source="cas_cams", as_of=date(2026, 11, 1))
    write(db_session, context, day=1, index=1)
    assert (read(db_session, context).value, read(db_session, context).as_of) == ("ok", date(2026, 11, 1))
    rollback_import_facts(db_session, [context[1][1].id])
    restored = read(db_session, context)
    assert (restored.state, restored.reason, restored.as_of) == ("unknown", "not_in_source", date(2026, 11, 28))


def test_unknown_is_stored_with_its_newest_reason(db_session, context):
    write(db_session, context, value=None, state="unknown", reason="not_in_source")
    write(db_session, context, value=None, state="unknown", reason="blank_in_statement", day=28)
    assert read(db_session, context).reason == "blank_in_statement"


def test_contradiction_keeps_encrypted_history_and_newest_history_first(db_session, context):
    write(db_session, context, fact="nominee", value={"registered": True, "names": ["Priya"]})
    write(db_session, context, fact="nominee", value={"registered": False, "names": None},
          source="mfcentral_detailed", day=20, index=1)
    assert read(db_session, context, "nominee").value == {"registered": False, "names": None}
    assert read(db_session, context, "nominee").reason == "only_yes_no"
    history = fact_history(db_session, context[0].id, "nominee")
    assert history[0].value["names"] == ["Priya"]


@pytest.mark.parametrize("fact,value", [("nominee", {"registered": True, "names": ["Priya"]}),
                                      ("email", "rahul@example.com"), ("mobile", "+919000000105")])
def test_personal_facts_are_encrypted_at_rest(db_session, context, fact, value):
    stored = write(db_session, context, fact=fact, value=value)
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert stored.value_encrypted and stored.value_hash == hash_text(canonical)
    assert stored.value == ({"registered": True} if fact == "nominee" else None)
    assert read(db_session, context, fact).value == value


def test_equal_canonical_values_have_equal_hashes(db_session, context):
    first = write(db_session, context, fact="nominee", value={"registered": True, "names": ["Priya"]})
    digest = first.value_hash
    write(db_session, context, fact="nominee", value={"names": ["Priya"], "registered": True}, day=20)
    assert first.value_hash == digest
    write(db_session, context, fact="nominee", value={"registered": False, "names": None}, day=28)
    assert first.value_hash != digest
    assert hash_text(" a ") != hash_text("A")


def test_rollback_restores_previous_value_and_removes_facts_without_history(db_session, context):
    write(db_session, context, value="ok")
    write(db_session, context, value="not_ok", day=20, index=1)
    write(db_session, context, fact="email", value="rahul@example.com", day=20, index=1)
    assert rollback_import_facts(db_session, [context[1][1].id]) == 2
    assert read(db_session, context).value == "ok"
    assert "email" not in read_facts(db_session, [context[0].id])[context[0].id]


def test_rollback_never_restores_a_deleted_import(db_session, context):
    write(db_session, context, value="ok")
    write(db_session, context, value="not_ok", day=20, index=1)
    write(db_session, context, value="ok_again", day=28, index=2)
    rollback_import_facts(db_session, [context[1][0].id, context[1][1].id])
    rollback_import_facts(db_session, [context[1][2].id])
    assert read_facts(db_session, [context[0].id]) == {context[0].id: {}}


def test_read_facts_returns_empty_dict_for_a_folio_with_none(db_session, context):
    assert read_facts(db_session, [context[0].id]) == {context[0].id: {}}


@pytest.mark.parametrize("state,value,reason", [("known", "ok", None), ("unknown", None, "not_in_source")])
def test_rollback_restores_older_support_for_unchanged_value(db_session, context, state, value, reason):
    write(db_session, context, state=state, value=value, reason=reason)
    write(db_session, context, state=state, value=value, reason=reason,
          source="mfcentral_detailed", day=20, index=1)
    rollback_import_facts(db_session, [context[1][1].id])
    restored = read(db_session, context)
    assert (restored.state, restored.value, restored.source, restored.as_of, restored.import_id) == (
        state, value, "cas_cams", date(2026, 11, 1), context[1][0].id)


@pytest.mark.parametrize("known_first", [False, True])
def test_same_date_known_beats_unknown_from_richer_source(db_session, context, known_first):
    entries = [("known", "ok", "cas_cams"), ("unknown", None, "mfcentral_detailed")]
    for state, value, source in entries if known_first else reversed(entries):
        write(db_session, context, state=state, value=value, source=source)
    assert (read(db_session, context).state, read(db_session, context).value) == ("known", "ok")


def test_rollback_does_not_promote_older_names_over_newer_status(db_session, context):
    write(db_session, context, fact="nominee", value={"registered": False, "names": None},
          source="mfcentral_detailed", day=20)
    write(db_session, context, fact="nominee", value={"registered": True, "names": None},
          source="mfcentral_detailed", day=28, index=2)
    write(db_session, context, fact="nominee", value={"registered": True, "names": ["Priya"]},
          day=1, index=1)
    rollback_import_facts(db_session, [context[1][2].id])
    current = read(db_session, context, "nominee")
    assert (current.value, current.as_of, current.import_id) == (
        {"registered": False, "names": None}, date(2026, 11, 20), context[1][0].id)
