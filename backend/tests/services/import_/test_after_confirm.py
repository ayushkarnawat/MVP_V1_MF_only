import uuid
from datetime import date
from decimal import Decimal

import pytest

from app.models.folio import Folio
from app.models.imports import Import
from app.models.enums import ImportStatus, SourceCasType
from datetime import datetime, timezone
from app.services.import_ import after_confirm, file_storage
from app.services.import_.coverage import coverage_for_member
from app.services.import_.facts import read_facts
from app.services.import_.people import NomineeEntry, ParsedFolioFacts, folio_key
from tests.services.import_.source_layer.builders import AMC, cas_statement, make_member, upload
from tests.api.import_helpers import seed_master_scheme


@pytest.fixture(autouse=True)
def storage(tmp_path, monkeypatch):
    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)


def statement(end):
    parsed = cas_statement(start=date(2026, 4, 1), end=end, rows=[(date(2026, 5, 1), "10")])
    parsed.investor.email = "rahul@example.com"
    parsed.folio_facts[(AMC, folio_key(parsed.schemes[0].folio))] = ParsedFolioFacts(
        kyc="NOT OK", pan_kyc="OK", nominees=[NomineeEntry("Priya Sharma")], printed=True)
    return parsed


def test_nothing_new_moves_coverage_row_is_not_blocking(db_session, monkeypatch):
    member = make_member(db_session)
    calls = []
    original = after_confirm.after_confirm

    def observe(*args, **kwargs):
        calls.append(kwargs["people"])
        return original(*args, **kwargs)

    monkeypatch.setattr(after_confirm, "after_confirm", observe)
    upload(db_session, member, statement(date(2026, 9, 30)))
    second = upload(db_session, member, statement(date(2026, 10, 31)))
    assert second.added == 0 and len(calls) == 2
    assert coverage_for_member(db_session, member.id)[0].covered_to == date(2026, 10, 31)
    folio = db_session.query(Folio).one()
    assert folio.last_seen_import_id == uuid.UUID(second.import_id)
    facts = read_facts(db_session, [folio.id])[folio.id]
    assert facts["kyc"].value == "not_ok"
    assert facts["nominee"].value == {"registered": True, "names": ["Priya Sharma"]}
    assert all(f.as_of == date(2026, 10, 31) for f in facts.values())


def test_after_confirm_writes_no_pan_or_token_to_log(db_session, caplog):
    member = make_member(db_session)
    parsed = statement(date(2026, 10, 31))
    parsed.investor.pan = "ABCDE1234K"
    upload(db_session, member, parsed)
    assert all(value not in caplog.text for value in ["ABCDE1234K", "Priya Sharma", "rahul@example.com"])


def test_confirm_hook_failure_rolls_back_with_no_partial_import(db_session, monkeypatch):
    member = make_member(db_session)

    def fail(*args, **kwargs):
        raise RuntimeError("hook failure")

    monkeypatch.setattr(after_confirm, "after_confirm", fail)
    with pytest.raises(RuntimeError, match="hook failure"):
        upload(db_session, member, statement(date(2026, 10, 31)))
    assert db_session.query(Import).filter_by(status="confirmed").count() == 0
    assert db_session.query(Folio).count() == 0


@pytest.fixture
def confirmed(db_session):
    member = make_member(db_session)
    scheme = seed_master_scheme(db_session)
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number="1001/1")
    now = datetime.now(timezone.utc)
    rec = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED,
                 source_cas_type=SourceCasType.CAMS, statement_to_date=date(2026, 10, 31),
                 uploaded_at=now, confirmed_at=now)
    db_session.add_all([folio, rec])
    db_session.flush()
    parsed = statement(rec.statement_to_date)
    person = after_confirm.ConfirmedPerson(rec.id, member.id, [folio.id], {parsed.schemes[0].key: folio.id})
    return member, folio, rec, parsed, person


def test_hook_completes_initial_drafts_from_same_import(db_session, confirmed):
    from app.services.import_.facts import write_fact

    member, folio, rec, parsed, person = confirmed
    write_fact(db_session, folio_id=folio.id, fact="nominee", value=None, state="unknown",
               reason="blank_in_statement", source="cas_cams", as_of=rec.statement_to_date, import_id=rec.id)
    after_confirm.after_confirm(db_session, user_id=member.user_id, people=[person],
                                parse_result=parsed, before_values={}, now=rec.confirmed_at)
    facts = read_facts(db_session, [folio.id])[folio.id]
    assert facts["nominee"].value == {"registered": True, "names": ["Priya Sharma"]}
    assert facts["email"].reason == "from_request"
    assert facts["kyc"].value == "not_ok"
    assert folio.last_seen_source == "cams" and folio.last_seen_import_id == rec.id


def test_optional_failure_keeps_sighting_and_warns_without_personal_log(db_session, confirmed, monkeypatch, caplog):
    from app.services.import_ import facts, post_import

    member, folio, rec, parsed, person = confirmed
    original = facts.write_fact

    def fail(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("rahul@example.com Priya Sharma")

    monkeypatch.setattr(facts, "write_fact", fail)
    warnings = []
    after_confirm.after_confirm(db_session, user_id=member.user_id, people=[person], parse_result=parsed,
                                before_values={}, now=rec.confirmed_at, warnings=warnings)
    assert warnings == [post_import.DETAILS_WARNING]
    assert folio.last_seen_import_id == rec.id
    assert read_facts(db_session, [folio.id])[folio.id] == {}
    assert "RuntimeError" in caplog.text
    assert "rahul@example.com" not in caplog.text and "Priya Sharma" not in caplog.text


def test_hook_falls_back_to_shared_parser_drafts(db_session, confirmed):
    from app.services.import_.facts import FactDraft

    member, folio, rec, parsed, person = confirmed
    parsed.folio_facts = {}
    parsed.schemes[0].facts = {"kyc": FactDraft("kyc", "ok", "known", None),
                               "nominee": FactDraft("nominee", {"registered": True, "names": ["Dev Sharma"]}, "known", None)}
    after_confirm.after_confirm(db_session, user_id=member.user_id, people=[person],
                                parse_result=parsed, before_values={}, now=rec.confirmed_at)
    saved = read_facts(db_session, [folio.id])[folio.id]
    assert saved["nominee"].value["names"] == ["Dev Sharma"]
    assert saved["kyc"].value == "ok"


def test_units_issue_notifies_once_and_fix_notifies(db_session, monkeypatch):
    member = make_member(db_session)
    calls = []
    monkeypatch.setattr("app.services.folio_health.view.notify", lambda *a, **kw: calls.append(kw))
    upload(db_session, member, statement(date(2026, 9, 30)))
    calls.clear()
    for end, closing, expected in [(date(2026, 10, 31), "11", (1, 0)),
                                   (date(2026, 11, 15), "11", None),
                                   (date(2026, 11, 30), "10", (0, 1))]:
        parsed = statement(end)
        parsed.schemes[0].close_units = Decimal(closing)
        response = upload(db_session, member, parsed)
        if expected is None:
            assert calls == []
        else:
            assert len(calls) == 1
            assert (calls[0]["facts"]["new_count"], calls[0]["facts"]["fixed_count"]) == expected
            assert calls[0]["dedupe_key"] == f"folio_health:{member.user_id}:{response.import_id}"
        calls.clear()


def test_already_missing_folio_is_not_reannounced(db_session, monkeypatch):
    member = make_member(db_session)
    calls = []
    monkeypatch.setattr("app.services.folio_health.view.notify", lambda *a, **kw: calls.append(kw))
    upload(db_session, member, statement(date(2026, 9, 30)))
    calls.clear()
    for end in [date(2026, 10, 31), date(2026, 11, 30)]:
        parsed = statement(end)
        parsed.schemes[0].folio = "2002/1"
        for row in parsed.transactions:
            row.folio = "2002/1"
        parsed.people[0].folio_keys = [(AMC, "2002/1")]
        parsed.folio_facts = {(AMC, "2002/1"): next(iter(parsed.folio_facts.values()))}
        response = upload(db_session, member, parsed)
        if end.month == 10:
            assert len(calls) == 1
            assert calls[0]["facts"]["new_count"] >= 1
        else:
            assert calls == []
        calls.clear()


def test_unchanged_nominee_preserves_before_snapshot_and_does_not_notify(db_session, monkeypatch):
    from app.services.folio_health.view import health_view
    from app.services.import_.facts import FactDraft, fact_history

    member = make_member(db_session)
    calls = []
    monkeypatch.setattr("app.services.folio_health.view.notify", lambda *a, **kw: calls.append(kw))
    responses = []
    for end in [date(2026, 9, 30), date(2026, 10, 31)]:
        parsed = statement(end)
        parsed.folio_facts[(AMC, "1001/1")].nominees = []
        parsed.schemes[0].facts["nominee"] = FactDraft(
            "nominee", {"registered": False, "names": None}, "known", None)
        responses.append(upload(db_session, member, parsed))
        if end.month == 9:
            calls.clear()
    assert calls == []
    folio = db_session.query(Folio).one()
    history = fact_history(db_session, folio.id, "nominee")
    assert any(f.import_id == uuid.UUID(responses[0].import_id) and not f.value["registered"] for f in history)
    before = health_view(db_session, user_id=member.user_id, member_id=None,
                         now=datetime.now(timezone.utc), _before_import_ids=[uuid.UUID(responses[1].import_id)])
    assert before.counts["nominee_missing"] == 1
