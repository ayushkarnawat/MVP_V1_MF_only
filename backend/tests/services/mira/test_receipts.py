from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models.enums import ImportStatus
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraThread, MiraTurn
from app.models.reference import NavHistory, Scheme
from app.models.user import HouseholdMember, User
from app.services.mira.errors import MiraError
from app.services.mira.receipts import open_receipt, save_receipt


def setup_receipt(db):
    user = User(phone_number="+919000000021", created_at=datetime.now(timezone.utc))
    other = User(phone_number="+919000000022", created_at=datetime.now(timezone.utc))
    db.add_all([user, other])
    db.flush()
    thread = MiraThread(user_id=user.id)
    db.add(thread)
    db.flush()
    turn = MiraTurn(user_id=user.id, thread_id=thread.id, question_encrypted="encrypted", language="en", route_step="quick", skill_keys=["portfolio.returns", "portfolio.total_value"])
    db.add(turn)
    db.flush()
    figure = SimpleNamespace(key="total", value=Decimal("123456789012345.67"), unit="inr", owner="family", period=None, as_of=date(2026, 12, 28))
    result = SimpleNamespace(figures=(figure,), rows={}, missing=(), formula="Stored page total", data_dates={"nav": date(2026, 12, 28)}, card="home-wealth")
    return user, other, save_receipt(db, turn, "portfolio.total_value", result)


def test_receipt_of_another_user_is_not_found(db_session):
    user, other, receipt_id = setup_receipt(db_session)
    with pytest.raises(MiraError, match="not_found"):
        open_receipt(db_session, other, receipt_id)
    with pytest.raises(MiraError, match="not_found"):
        open_receipt(db_session, user, "invalid")


def held_fund(db, user, amfi):
    member = HouseholdMember(user_id=user.id, name="Invented Person", created_at=datetime.now(timezone.utc))
    scheme = Scheme(name=f"Invented Fund {amfi}", amfi_code=amfi, amc_name="Invented AMC", sebi_category="Equity")
    db.add_all([member, scheme])
    db.flush()
    db.add(Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number=f"SYN-{amfi}", last_seen_as_of=date(2026, 12, 28)))
    db.flush()
    return member, scheme


def add_price(db, scheme, day):
    db.add(NavHistory(scheme_id=scheme.id, date=day, nav=Decimal("50.1234")))
    db.flush()


def test_receipt_same_after_new_prices(db_session):
    user, _, receipt_id = setup_receipt(db_session)
    before = open_receipt(db_session, user, receipt_id)
    assert before.newer_data is False
    _, held = held_fund(db_session, user, 999999)
    add_price(db_session, held, date(2026, 12, 29))
    after = open_receipt(db_session, user, receipt_id)
    assert after.newer_data is True
    assert before.figures == after.figures
    assert after.figures[0].value == "₹12,34,56,78,90,12,345.67"


def test_other_peoples_prices_are_not_newer_data(db_session):
    user, other, receipt_id = setup_receipt(db_session)
    _, foreign = held_fund(db_session, other, 999998)
    add_price(db_session, foreign, date(2026, 12, 29))
    assert open_receipt(db_session, user, receipt_id).newer_data is False


def test_a_new_statement_is_newer_data(db_session):
    user, _, receipt_id = setup_receipt(db_session)
    member, _ = held_fund(db_session, user, 999997)
    db_session.add(Import(household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=datetime.now(timezone.utc)))
    db_session.flush()
    assert open_receipt(db_session, user, receipt_id).newer_data is True


def test_receipt_speaks_words_in_both_languages(db_session):
    from app.services.mira.status import set_preferences
    user, _, receipt_id = setup_receipt(db_session)
    english = open_receipt(db_session, user, receipt_id)
    assert (english.title, english.figures[0].label, english.figures[0].sub) == ("Total value", "Total", "family")
    assert (english.data_dates[0].label, english.data_dates[0].value) == ("Prices of", "28 December 2026")
    set_preferences(db_session, user, language="hi")
    hindi = open_receipt(db_session, user, receipt_id)
    assert (hindi.title, hindi.data_dates[0].value) == ("कुल रकम", "28 दिसंबर 2026")
    assert "portfolio." not in english.model_dump_json() + hindi.model_dump_json()


def test_every_skill_has_a_title_and_a_formula():
    """A worker lists the keys that fail here in the report. Claude writes the words."""
    from app.services.mira.registry import all_skills
    from app.services.mira.templates.working import TEXTS
    wanted = {f"{entry.key}.{part}" for entry in all_skills() for part in ("title", "formula")}
    assert sorted(wanted - TEXTS.keys()) == []


def test_receipt_registered_as_print_document(db_session, monkeypatch):
    from app.services.reports.registry import report_kind
    from app.services.mira import status
    from tests.services.mira.test_status import publish, EVIDENCE
    user, _, receipt_id = setup_receipt(db_session)
    publish(db_session, ('mira',))
    status.set_consent(db_session, user, 'mira', True, EVIDENCE)
    monkeypatch.setattr(status, 'flag_enabled', lambda *a, **k: True)
    registration = report_kind("mira_receipt")
    params = registration.validate(db_session, user, {"id": receipt_id})
    document = registration.build(db_session, user, params, lambda *args: None)
    assert document.kind == "mira_receipt"
    assert "₹12,34,56,78,90,12,345.67" in document.model_dump_json()
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        registration.validate(db_session, user, {"id": "bad"})
    assert exc.value.status_code == 404


def test_receipt_report_can_use_report_library(db_session, monkeypatch):
    from app.services.reports import library
    from uuid import uuid4
    user, _, receipt_id = setup_receipt(db_session)
    monkeypatch.setattr(library, '_owned', lambda *args: SimpleNamespace(
        kind='report', report_kind='mira_receipt', report_params={'id': receipt_id}))
    assert library.again_params(db_session, user_id=user.id, document_id=uuid4()) == ('mira_receipt', {'id': receipt_id})


def test_receipt_report_can_be_saved_by_existing_pipeline(db_session, monkeypatch):
    from app.services.vault import documents
    user, _, receipt_id = setup_receipt(db_session)
    monkeypatch.setattr(documents, 'file_document', lambda *args, **kwargs: SimpleNamespace())
    result = documents.save_report(db_session, user_id=user.id, member_ids=[], kind='mira_receipt',
                                   params={'id': receipt_id}, pdf=b'synthetic', title='Synthetic receipt')
    assert result.report_kind == 'mira_receipt'
