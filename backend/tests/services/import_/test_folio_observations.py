from dataclasses import replace
from datetime import date, datetime, timezone

import pytest

from app.models.enums import ImportStatus, SourceCasType
from app.models.folio import Folio
from app.models.folio_fact import FolioFact
from app.models.imports import Import
from app.services.import_.facts import read_facts
from app.services.import_.folio_observations import FolioObservation, NomineeObservation, record_observations
from app.services.import_.people import NomineeEntry
from tests.api.import_helpers import seed_master_scheme
from tests.services.import_.source_layer.builders import make_member

DAY = date(2026, 10, 31)


@pytest.fixture
def holding(db_session):
    member = make_member(db_session)
    scheme = seed_master_scheme(db_session)
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number="1001/1")
    db_session.add(folio)
    db_session.flush()
    return folio


def record(db, folios, *, source=SourceCasType.CAMS, end=DAY):
    now = datetime.now(timezone.utc)
    rec = Import(household_member_id=folios[0].household_member_id, status=ImportStatus.CONFIRMED,
                 source_cas_type=source, statement_to_date=end, uploaded_at=now, confirmed_at=now)
    db.add(rec)
    db.flush()
    return rec


def observation(folio, **changes):
    return replace(FolioObservation(
        folio_id=folio.id, source="cas_detailed", as_of=DAY,
        nominee=NomineeObservation("named", True, (NomineeEntry("Priya Sharma"),)),
        kyc="OK", pan_kyc="NOT OK", email="rahul@example.com", mobile=None, email_from_request=True,
    ), **changes)


def test_cas_detailed_writes_five_facts_per_folio(db_session, holding):
    rec = record(db_session, [holding])
    record_observations(db_session, import_id=rec.id, observations=[observation(holding)])
    facts = read_facts(db_session, [holding.id])[holding.id]
    assert set(facts) == {"nominee", "kyc", "pan_kyc", "email", "mobile"}
    assert facts["nominee"].value == {"registered": True, "names": ["Priya Sharma"]}
    assert facts["kyc"].value == "ok" and facts["pan_kyc"].value == "not_ok"
    assert {f.source for f in facts.values()} == {"cas_cams"}
    personal = db_session.query(FolioFact).filter(FolioFact.fact.in_(["nominee", "email"])).all()
    assert all(f.value_encrypted and f.value_hash for f in personal)
    assert "Priya" not in str([f.value for f in personal])


def test_summary_cas_nominee_unknown_reason(db_session, holding):
    rec = record(db_session, [holding])
    record_observations(db_session, import_id=rec.id,
                        observations=[observation(holding, source="cas_summary", nominee=None)])
    fact = read_facts(db_session, [holding.id])[holding.id]["nominee"]
    assert (fact.state, fact.reason) == ("unknown", "summary_statement")


def test_absent_facts_have_not_in_source_reason(db_session, holding):
    rec = record(db_session, [holding])
    record_observations(db_session, import_id=rec.id, observations=[observation(
        holding, nominee=None, kyc=None, pan_kyc=None, email=None)])
    assert all((f.state, f.reason) == ("unknown", "not_in_source")
               for f in read_facts(db_session, [holding.id])[holding.id].values())


def test_cas_mobile_unknown_not_in_source(db_session, holding):
    rec = record(db_session, [holding])
    record_observations(db_session, import_id=rec.id,
                        observations=[observation(holding, mobile="+919800000104")])
    fact = read_facts(db_session, [holding.id])[holding.id]["mobile"]
    assert (fact.state, fact.reason, fact.value) == ("unknown", "not_in_source", None)


def test_email_recorded_for_every_folio_marked_from_request(db_session, holding):
    other = Folio(household_member_id=holding.household_member_id, scheme_id=holding.scheme_id,
                  folio_number="1002/1")
    db_session.add(other)
    db_session.flush()
    rec = record(db_session, [holding, other])
    record_observations(db_session, import_id=rec.id, observations=[observation(f) for f in (holding, other)])
    for facts in read_facts(db_session, [holding.id, other.id]).values():
        assert facts["email"].value == "rahul@example.com"
        assert facts["email"].reason == "from_request"


def test_mfcentral_yes_no_keeps_cas_names(db_session, holding):
    rec = record(db_session, [holding])
    record_observations(db_session, import_id=rec.id, observations=[observation(holding)])
    for day, present, names in [(date(2026, 11, 1), True, ["Priya Sharma"]),
                                (date(2026, 11, 2), False, None)]:
        rec = record(db_session, [holding], source=SourceCasType.MFCENTRAL, end=day)
        record_observations(db_session, import_id=rec.id, observations=[observation(
            holding, source="mfcentral_detailed", as_of=day,
            nominee=NomineeObservation("yes_no_only", present), email_from_request=False)])
        assert read_facts(db_session, [holding.id])[holding.id]["nominee"].value == {
            "registered": present, "names": names}


def test_mfcentral_only_member_nominee_names_unknown_only_yes_no(db_session, holding):
    rec = record(db_session, [holding], source=SourceCasType.MFCENTRAL)
    record_observations(db_session, import_id=rec.id, observations=[observation(
        holding, source="mfcentral_summary", nominee=NomineeObservation("yes_no_only", True),
        mobile="+919800000104", email_from_request=False)])
    facts = read_facts(db_session, [holding.id])[holding.id]
    assert facts["nominee"].value == {"registered": True, "names": None}
    assert facts["nominee"].reason == "only_yes_no"
    assert facts["mobile"].value == "+919800000104"


def test_mixed_newest_wins_same_date_richer_source(db_session, holding):
    rec = record(db_session, [holding])
    record_observations(db_session, import_id=rec.id, observations=[observation(holding)])
    rec = record(db_session, [holding], source=SourceCasType.MFCENTRAL)
    record_observations(db_session, import_id=rec.id, observations=[observation(
        holding, source="mfcentral_detailed", kyc="ON HOLD", nominee=None)])
    facts = read_facts(db_session, [holding.id])[holding.id]
    assert facts["kyc"].value == "on_hold"
    assert facts["nominee"].value["names"] == ["Priya Sharma"]


@pytest.mark.parametrize("source", [SourceCasType.CAMS, SourceCasType.KFINTECH, SourceCasType.MFCENTRAL])
def test_last_seen_set_for_every_observed_folio(db_session, holding, source):
    rec = record(db_session, [holding], source=source)
    source_name = "mfcentral_detailed" if source == SourceCasType.MFCENTRAL else "cas_detailed"
    record_observations(db_session, import_id=rec.id, observations=[observation(holding, source=source_name)])
    assert (holding.last_seen_as_of, holding.last_seen_source, holding.last_seen_import_id) == (DAY, source.value, rec.id)


def test_older_observation_does_not_move_last_seen_back(db_session, holding):
    rec = record(db_session, [holding])
    record_observations(db_session, import_id=rec.id, observations=[observation(holding)])
    older = record(db_session, [holding], end=date(2026, 9, 30))
    record_observations(db_session, import_id=older.id,
                        observations=[observation(holding, as_of=older.statement_to_date)])
    assert holding.last_seen_import_id == rec.id and holding.last_seen_as_of == DAY


def test_observations_cannot_write_another_members_folio(db_session, holding):
    outsider = make_member(db_session, "Asha")
    rec = record(db_session, [holding])
    rec.household_member_id = outsider.id
    db_session.flush()
    with pytest.raises(ValueError, match="member"):
        record_observations(db_session, import_id=rec.id, observations=[observation(holding)])


def test_observation_repr_contains_no_personal_values(holding):
    value = repr(observation(holding, mobile="+919800000104"))
    assert all(secret not in value for secret in ["Priya Sharma", "rahul@example.com", "+919800000104"])


def test_completing_current_import_draft_preserves_rollback_history(db_session, holding):
    from app.services.import_.facts import rollback_import_facts, write_fact

    first = record(db_session, [holding], end=date(2026, 9, 30))
    record_observations(db_session, import_id=first.id, observations=[observation(
        holding, as_of=first.statement_to_date, nominee=NomineeObservation("named", True, (NomineeEntry("Dev Sharma"),)))])
    second = record(db_session, [holding])
    write_fact(db_session, folio_id=holding.id, fact="nominee", value={"registered": True, "names": ["Priya Sharma"]},
               state="known", reason=None, source="cas_cams", as_of=DAY, import_id=second.id)
    record_observations(db_session, import_id=second.id, observations=[observation(holding)])
    rollback_import_facts(db_session, [second.id])
    assert read_facts(db_session, [holding.id])[holding.id]["nominee"].value["names"] == ["Dev Sharma"]
