"""S1-S16 across CAS-only, MF Central-only and alternating source histories."""

import copy
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.config import settings
from app.models.app_settings import FeatureFlag
from app.models.enums import TransactionOrigin, TransactionType
from app.models.folio import Folio
from app.models.source_difference import SourceDifference
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember
from app.services.dashboard.holdings import _process_folio_lots
from app.services.import_.confirm_people import AlreadyImportedError
from app.services.import_.coverage import coverage_for_member, last_route, missing_folios
from app.services.import_.deletion import delete_import
from app.services.import_.facts import FACTS, read_facts
from app.services.import_.source_rows import SourceUnavailable
from app.services.import_.unknown_reasons import UnknownReason, unknown_reason_for
from app.services.mfc_quota import available_routes, check
from app.services.settings import clear_settings_cache
from tests.services.import_.source_layer.builders import as_route, make_member, mfc_pull, three_way, upload

pytestmark = pytest.mark.parametrize("mode", ["cas", "mfcentral", "mixed"])
NOW = datetime(2026, 12, 31, tzinfo=timezone.utc)


@pytest.fixture
def member(db_session, tmp_path, monkeypatch):
    from app.services.import_ import file_storage

    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)
    clear_settings_cache()
    return make_member(db_session)


def ledger(db, member_id):
    rows = db.query(Transaction).join(Folio).filter(Folio.household_member_id == member_id).all()
    return sorted((row.date, row.type.value, row.amount, row.units, row.nav, row.stamp_duty, row.occurrence) for row in rows)


def current_facts(db, member_id):
    folio = db.query(Folio).filter_by(household_member_id=member_id).one()
    return folio, read_facts(db, [folio.id])[folio.id]


def test_s1_cas_only_every_fact_shows_its_reason(db_session, member, mode):
    first = mfc_pull("detailed_alpha_oct.json")
    statements = [first, mfc_pull("detailed_alpha_oct.json", toDate="2026-11-30")] if mode == "mixed" else [first]
    three_way(db_session, member, statements, mode=mode)
    folio, values = current_facts(db_session, member.id)
    assert {"kyc", "nominee"} <= values.keys()
    for fact in FACTS:
        explanation = unknown_reason_for(db_session, member_id=member.id, folio_id=folio.id, fact=fact, now=NOW)
        assert explanation is None or isinstance(explanation, UnknownReason)
        if fact not in values or values[fact].state != "known":
            assert explanation is not None
    if mode == "cas":
        assert unknown_reason_for(db_session, member_id=member.id, folio_id=folio.id, fact="lien", now=NOW) == UnknownReason.NOT_IN_SOURCE
    assert [row.source for row in coverage_for_member(db_session, member.id)] == (["cas", "mfcentral"] if mode == "mixed" else [mode])


def test_s2_mfc_only_nominee_shows_only_yes_no(db_session, member, mode):
    full = mfc_pull("detailed_alpha_since_inception.json")
    statements = [full, mfc_pull("detailed_alpha_since_inception.json", toDate="2026-12-01")] if mode == "mixed" else [full]
    three_way(db_session, member, statements, mode=mode)
    folio, values = current_facts(db_session, member.id)
    if mode != "cas":
        assert values["nominee"].state == "known" and values["nominee"].reason == "only_yes_no"
    assert [row.source for row in coverage_for_member(db_session, member.id)] == (["cas", "mfcentral"] if mode == "mixed" else [mode])
    assert db_session.query(Transaction).filter_by(folio_id=folio.id, origin=TransactionOrigin.CAS_OPENING).count() == 0
    rows = db_session.query(Transaction).filter_by(folio_id=folio.id).order_by(Transaction.date).all()
    assert _process_folio_lots(rows)[0] == Decimal("25.000") and folio.units_check == "match"


def test_s3_cas_then_pull_same_period(db_session, member, mode):
    later = mfc_pull("detailed_alpha_oct.json", toDate="2026-11-30")
    later.schemes[0].facts["kyc"] = type(later.schemes[0].facts["kyc"])("kyc", "not_ok", "known", None)
    results = three_way(db_session, member, [mfc_pull("detailed_alpha_oct.json"), later], mode=mode)
    assert results[1].added == 0 and results[1].skipped == 1
    assert db_session.query(TransactionImport).count() == 2
    saved = db_session.query(Transaction).one()
    assert (saved.external_ref is not None) == (mode != "cas")
    assert max(row.covered_to for row in coverage_for_member(db_session, member.id)) == date(2026, 11, 30)
    assert current_facts(db_session, member.id)[1]["kyc"].value == "not_ok"


def test_s4_pull_then_cas_same_period(db_session, member, mode):
    later = mfc_pull("detailed_alpha_oct.json", toDate="2026-11-30")
    later.schemes[0].facts.pop("email", None)
    results = three_way(db_session, member, [mfc_pull("detailed_alpha_oct.json"), later], mode=mode, first_route="mfcentral")
    assert results[1].added == 0
    folio, values = current_facts(db_session, member.id)
    assert values["email"].value == "rahul@example.com"
    if mode != "cas":
        assert values["lien"].value is False
    if mode != "mfcentral":
        assert db_session.query(Transaction).filter_by(folio_id=folio.id).one().balance_units == Decimal("10")


def test_s5_alternating_cas_pull_cas_equals_one_full_import(db_session, member, mode):
    december = mfc_pull("detailed_alpha_nov.json", toDate="2026-12-31")
    three_way(db_session, member, [mfc_pull("detailed_alpha_oct.json"), mfc_pull("detailed_alpha_nov.json"), december], mode=mode)
    baseline = make_member(db_session, "Priya")
    upload(db_session, baseline, as_route(december, "mfcentral" if mode == "mfcentral" else "cas"))
    assert ledger(db_session, member.id) == ledger(db_session, baseline.id)
    assert last_route(db_session, member.id) == ("mfcentral" if mode == "mfcentral" else "cas")


def test_s6_mixed_by_member(db_session, member, mode):
    from app.services.import_.parser import mask_pan

    asha = HouseholdMember(id=uuid.uuid4(), user_id=member.user_id, name="Asha", created_at=NOW)
    db_session.add(asha)
    db_session.commit()
    route_a = "cas" if mode == "cas" else "mfcentral"
    route_b = "mfcentral" if mode == "mfcentral" else "cas"
    for person, route in ((member, route_a), (asha, route_b)):
        statement = mfc_pull("detailed_alpha_oct.json", investor={
            "name": person.name, "email": f"{person.name.casefold()}@example.com",
        })
        if person.id == member.id:
            # Complete Self's identity before importing another household member.
            synthetic_pan = f"ZZZPR{member.id.int % 10000:04d}Z"
            statement.investor.pan = statement.people[0].pan = synthetic_pan
            statement.investor.pan_masked = statement.people[0].pan_masked = mask_pan(synthetic_pan)
        upload(db_session, person, as_route(statement, route))
        assert last_route(db_session, person.id) == route
        own_rows = db_session.query(Transaction).join(Folio).filter(Folio.household_member_id == person.id).all()
        assert sum((row.units for row in own_rows), Decimal("0")) == Decimal("10")
    rows = db_session.query(Transaction).join(Folio).filter(Folio.household_member_id.in_([member.id, asha.id])).all()
    assert sum((row.units for row in rows), Decimal("0")) == Decimal("20")


def test_s7_different_folio_lists_no_false_missing_folio(db_session, member, mode):
    both = mfc_pull("detailed_beacon_crest_two_folios.json")
    only = copy.deepcopy(both)
    only.statement_to = date(2026, 11, 30)
    only.schemes = only.schemes[:1]
    only.transactions = [row for row in only.transactions if row.key == only.schemes[0].key]
    only.people[0].folio_keys = [(only.schemes[0].amc, only.schemes[0].folio)]
    three_way(db_session, member, [both, only], mode=mode)
    missing = missing_folios(db_session, member.id, source="mfcentral" if mode != "cas" else "cas")
    assert len(missing) == (0 if mode == "mixed" else 1)
    assert db_session.query(Folio).filter_by(household_member_id=member.id).count() == 2


def test_s8_tiny_differences(db_session, member, mode):
    later = mfc_pull("detailed_alpha_oct.json", toDate="2026-11-30")
    later.transactions[0].txn_date = date(2026, 5, 2)
    later.transactions[0].txn_type = TransactionType.PURCHASE_SIP
    assert three_way(db_session, member, [mfc_pull("detailed_alpha_oct.json"), later], mode=mode)[1].added == 0
    assert current_facts(db_session, member.id)[0].units_check == "match"
    other = make_member(db_session, "Priya")
    initial = mfc_pull("detailed_twins.json")
    initial.transactions[0].txn_date, initial.transactions[1].txn_date = date(2026, 5, 4), date(2026, 5, 6)
    # Legacy rows without IDs exercise ambiguity independently of ID matching.
    for row in initial.transactions:
        row.external_ref = None
    ambiguous = mfc_pull("detailed_alpha_oct.json", toDate="2026-11-30")
    ambiguous.transactions[0].txn_date = date(2026, 5, 5)
    ambiguous.transactions[0].txn_type = TransactionType.PURCHASE_SIP
    new = copy.deepcopy(ambiguous.transactions[0])
    new.txn_date, new.units, new.amount, new.external_ref = date(2026, 5, 20), Decimal("7"), Decimal("350"), "NEW"
    ambiguous.transactions.append(new)
    results = three_way(db_session, other, [initial, ambiguous], mode=mode)
    # CAS running balances select one twin; sources without balances remain ambiguous.
    assert (results[1].added, results[1].held) == ((1, 0) if mode == "cas" else (0, 2))
    assert db_session.query(SourceDifference).filter_by(
        member_id=other.id, kind="held_ambiguous", resolved_at=None).count() == (0 if mode == "cas" else 2)


def test_s9_same_day_twins_cas_then_pull(db_session, member, mode):
    results = three_way(db_session, member, [mfc_pull("detailed_twins.json"), mfc_pull("detailed_twins.json", toDate="2026-11-30")], mode=mode)
    assert [result.added for result in results] == [2, 0]
    assert db_session.query(Transaction).count() == 2


def test_s10_earlier_history_arrives_later(db_session, member, mode):
    partial = mfc_pull("detailed_alpha_oct.json")
    partial.schemes[0].open_units, partial.schemes[0].close_units = Decimal("20"), Decimal("30.0004")
    partial.schemes[0].valuation_cost = Decimal("1500")
    full = mfc_pull("detailed_alpha_since_inception.json")
    three_way(db_session, member, [partial, full], mode=mode)
    assert db_session.query(Transaction).filter_by(origin=TransactionOrigin.CAS_OPENING).count() == 0
    folio = current_facts(db_session, member.id)[0]
    actual = _process_folio_lots(db_session.query(Transaction).filter_by(folio_id=folio.id).order_by(Transaction.date).all())
    baseline = make_member(db_session, "Priya")
    upload(db_session, baseline, as_route(full, "mfcentral" if mode == "mfcentral" else "cas"))
    reference = current_facts(db_session, baseline.id)[0]
    expected = _process_folio_lots(db_session.query(Transaction).filter_by(folio_id=reference.id).order_by(Transaction.date).all())
    assert actual == expected and actual[0] == Decimal("25") and folio.units_check == "match"


def test_s11_nothing_new_moves_coverage(db_session, member, mode):
    results = three_way(db_session, member, [mfc_pull("detailed_alpha_oct.json"), mfc_pull("detailed_alpha_oct.json", toDate="2026-11-30")], mode=mode)
    assert results[1].added == 0 and results[1].skipped == 1
    assert max(row.covered_to for row in coverage_for_member(db_session, member.id)) == date(2026, 11, 30)


def test_s12_same_file_twice(db_session, member, mode):
    for index, route in enumerate(("cas", "mfcentral") if mode == "mixed" else (mode,)):
        person = member if index == 0 else make_member(db_session, "Priya")
        result = as_route(mfc_pull("detailed_alpha_oct.json"), route)
        upload(db_session, person, copy.deepcopy(result))
        with pytest.raises(AlreadyImportedError):
            upload(db_session, person, copy.deepcopy(result))


def test_s13_reversal_split_across_sources(db_session, member, mode):
    pair = mfc_pull("detailed_reversal_pair.json")
    results = three_way(db_session, member, [mfc_pull("detailed_alpha_oct.json"), pair], mode=mode)
    assert results[1].added == 1 and results[1].held == 0
    orphan = copy.deepcopy(pair)
    orphan.transactions = [row for row in orphan.transactions if row.txn_type == TransactionType.REVERSAL]
    other = make_member(db_session, "Priya")
    assert three_way(db_session, other, [orphan], mode=mode)[0].held == 1


def test_s14_units_disagree_after_import(db_session, member, mode):
    result = mfc_pull("detailed_alpha_oct.json")
    result.schemes[0].close_units = Decimal("10.012")
    assert three_way(db_session, member, [result], mode=mode)[0].added == 1
    folio = current_facts(db_session, member.id)[0]
    assert folio.units_check == "differs" and folio.units_check_diff == Decimal("0.012")
    assert db_session.query(SourceDifference).filter_by(kind="units_differ", resolved_at=None).count() == 1


def test_s15_delete_the_cas_after_s3(db_session, member, mode):
    results = three_way(db_session, member, [mfc_pull("detailed_alpha_oct.json"), mfc_pull("detailed_alpha_oct.json", toDate="2026-11-30")], mode=mode)
    deleted = delete_import(db_session, member.user_id, uuid.UUID(results[0].import_id), "person")
    assert deleted.deleted_transactions_count == 0 and db_session.query(Transaction).count() == 1
    assert [row.source for row in coverage_for_member(db_session, member.id)] == (["cas"] if mode == "cas" else ["mfcentral"])
    assert current_facts(db_session, member.id)[0].units_check == "match"


def test_s16_flag_off_and_mfc_down_fall_back_to_cas(db_session, member, mode):
    three_way(db_session, member, [mfc_pull("detailed_alpha_oct.json")], mode=mode)
    before = ledger(db_session, member.id)
    db_session.add(FeatureFlag(key="mfcentral", environment=settings.environment, on=False, approved_by="ops"))
    db_session.commit()
    clear_settings_cache()
    assert check(db_session, member.id, NOW).kind == "off"
    assert available_routes(db_session, member.id, NOW, mfc_responding=False) == ["cas"]

    def unavailable(result):
        raise SourceUnavailable()
    with pytest.raises(SourceUnavailable):
        three_way(db_session, member, [mfc_pull("detailed_alpha_oct.json", toDate="2026-11-30")],
                  mode="mfcentral", adapter=unavailable)
    assert ledger(db_session, member.id) == before
