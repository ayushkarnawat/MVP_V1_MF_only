"""Unknown values retain a precise reason and settings control staleness."""

import json
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from app.models.app_settings import AppSetting
from app.models.enums import ImportStatus, SourceCasType, TransactionOrigin, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.member_coverage import MemberCoverage, FolioSighting
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.import_.facts import write_fact
from app.services.import_.unknown_reasons import UnknownReason, reason_sentence, unknown_reason_for

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def test_sentences_match_shared_fixture_and_plain_copy():
    path = Path(__file__).resolve().parents[3] / "fixtures" / "unknown_reason_sentences.json"
    sentences = json.loads(path.read_text(encoding="utf-8"))
    context = {"fact_label": "lien status", "date": "1 Nov 2026", "source": "CAS", "month_year": "April 2026"}
    assert set(sentences) == {reason.value for reason in UnknownReason}
    for code, sentence in sentences.items():
        result = reason_sentence(UnknownReason(code), **context)
        assert result == sentence.format(**context)
        assert " pp" not in result and "—" not in result and "N/A" not in result
    assert reason_sentence(UnknownReason.NOT_IN_SOURCE, flag="off") == "Only MF Central shows this. Coming soon."


@pytest.fixture
def context(db_session):
    user = User(id=uuid.uuid4(), phone_number="+919000000109", created_at=NOW)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name="Rahul", created_at=NOW)
    scheme = Scheme(id=uuid.uuid4(), name="Alpha Fund", amc_name="Alpha Mutual Fund", sebi_category="Equity")
    db_session.add_all([member, scheme])
    db_session.flush()
    folio = Folio(id=uuid.uuid4(), household_member_id=member.id, scheme_id=scheme.id, folio_number="1001/1")
    record = Import(id=uuid.uuid4(), household_member_id=member.id, status=ImportStatus.CONFIRMED,
        source_cas_type=SourceCasType.CAMS, uploaded_at=NOW, confirmed_at=NOW, raw_parser_output={"cas_type": "DETAILED"})
    db_session.add_all([folio, record])
    db_session.flush()
    db_session.add(MemberCoverage(member_id=member.id, source="cas", covered_to=date(2026, 11, 30), last_import_id=record.id))
    db_session.commit()
    return member, folio, record


def reason(db, context, fact="kyc", now=NOW):
    return unknown_reason_for(db, member_id=context[0].id, folio_id=context[1].id, fact=fact, now=now)


def put(db, context, *, fact="kyc", value="ok", state="known", reason=None, as_of=date(2026, 11, 1), source="cas_cams"):
    return write_fact(db, folio_id=context[1].id, fact=fact, value=value, state=state, reason=reason,
                      source=source, as_of=as_of, import_id=context[2].id)


def test_summary_only_member_gets_summary_statement(db_session, context):
    context[2].raw_parser_output = {"cas_type": "SUMMARY"}
    db_session.flush()
    assert reason(db_session, context) == UnknownReason.SUMMARY_STATEMENT


def test_cas_only_cannot_supply_lien(db_session, context):
    assert reason(db_session, context, "lien") == UnknownReason.NOT_IN_SOURCE


def test_mfc_only_nominee_names_show_only_yes_no(db_session, context):
    db_session.query(MemberCoverage).delete()
    db_session.add(MemberCoverage(member_id=context[0].id, source="mfcentral", covered_to=date(2026, 11, 30)))
    put(db_session, context, fact="nominee", value={"registered": True, "names": None}, source="mfcentral_detailed")
    assert reason(db_session, context, "nominee") == UnknownReason.ONLY_YES_NO


def test_blank_statement_reason_is_preserved(db_session, context):
    put(db_session, context, value=None, state="unknown", reason="blank_in_statement")
    assert reason(db_session, context) == UnknownReason.BLANK_IN_STATEMENT


def test_stale_threshold_comes_from_setting(db_session, context):
    db_session.add(AppSetting(key="facts.stale_months", value=3, effective_from=date(2026, 1, 1), approved_by="ops"))
    put(db_session, context, as_of=date(2026, 8, 1))
    assert reason(db_session, context) == UnknownReason.STALE


def test_six_calendar_month_boundary_is_not_stale(db_session, context):
    put(db_session, context, as_of=date(2026, 6, 1))
    assert reason(db_session, context) is None
    assert reason(db_session, context, now=datetime(2026, 12, 2, tzinfo=timezone.utc)) == UnknownReason.STALE


def test_folio_not_seen_in_mfcentral_fetch(db_session, context):
    member, folio, record = context
    db_session.add_all([MemberCoverage(member_id=member.id, source="mfcentral", covered_to=date(2026, 11, 30)),
                       FolioSighting(folio_id=folio.id, source="cas", as_of=date(2026, 10, 31), import_id=record.id)])
    db_session.flush()
    assert reason(db_session, context) == UnknownReason.FOLIO_NOT_SEEN


def test_opening_without_earlier_purchase_means_history_incomplete(db_session, context):
    _, folio, record = context
    db_session.add(Transaction(folio_id=folio.id, import_id=record.id, type=TransactionType.OPENING_BALANCE,
        date=date(2026, 4, 1), units=Decimal("10"), amount=Decimal("500"), nav=Decimal("50"), origin=TransactionOrigin.CAS_OPENING))
    db_session.flush()
    assert reason(db_session, context, "history") == UnknownReason.HISTORY_INCOMPLETE


def test_known_fresh_fact_has_no_unknown_reason(db_session, context):
    put(db_session, context)
    assert reason(db_session, context) is None
