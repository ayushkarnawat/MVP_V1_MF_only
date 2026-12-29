from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models.mira import MiraThread, MiraTurn
from app.models.reference import NavHistory, Scheme
from app.models.user import User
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
    turn = MiraTurn(user_id=user.id, thread_id=thread.id, question_encrypted="encrypted", language="en", route_step="quick", skill_keys=["portfolio.total_value"])
    db.add(turn)
    db.flush()
    figure = SimpleNamespace(key="total", value=Decimal("123456789012345.67"), unit="inr", owner="family", period=None, as_of=date(2026, 12, 28))
    result = SimpleNamespace(figures=(figure,), rows={}, missing=(), formula="Stored page total", data_dates={"nav": date(2026, 12, 28)}, card="home-wealth")
    return user, other, save_receipt(db, turn, result)


def test_receipt_of_another_user_is_not_found(db_session):
    user, other, receipt_id = setup_receipt(db_session)
    with pytest.raises(MiraError, match="not_found"):
        open_receipt(db_session, other, receipt_id)
    with pytest.raises(MiraError, match="not_found"):
        open_receipt(db_session, user, "invalid")


def test_receipt_same_after_new_prices(db_session):
    user, _, receipt_id = setup_receipt(db_session)
    before = open_receipt(db_session, user, receipt_id)
    assert before.newer_data is False
    scheme = Scheme(name="Invented Fund", amfi_code=999999, amc_name="Invented AMC", sebi_category="Equity")
    db_session.add(scheme)
    db_session.flush()
    db_session.add(NavHistory(scheme_id=scheme.id, date=date(2026, 12, 29), nav=Decimal("50.1234")))
    db_session.flush()
    after = open_receipt(db_session, user, receipt_id)
    assert after.newer_data is True
    assert before.figures == after.figures
    assert after.figures[0].value == "123456789012345.67"


def test_receipt_registered_as_print_document(db_session):
    from app.services.reports.registry import report_kind
    user, _, receipt_id = setup_receipt(db_session)
    registration = report_kind("mira_receipt")
    params = registration.validate(db_session, user, {"id": receipt_id})
    document = registration.build(db_session, user, params, lambda *args: None)
    assert document.kind == "mira_receipt"
    assert "123456789012345.67" in document.model_dump_json()
    with pytest.raises(MiraError, match="not_found"):
        registration.validate(db_session, user, {"id": "bad"})


def test_receipt_report_can_use_report_library(db_session, monkeypatch):
    from app.services.reports import library
    from uuid import uuid4
    user, _, receipt_id = setup_receipt(db_session)
    monkeypatch.setattr(library, '_owned', lambda *args: SimpleNamespace(
        kind='report', report_kind='mira_receipt', report_params={'id': receipt_id}))
    assert library.again_params(db_session, user_id=user.id, document_id=uuid4()) == ('mira_receipt', {'id': receipt_id})


@pytest.mark.xfail(strict=True, reason='A1 run note says Vault allows mira_receipt, but vault.documents.save_report rejects it; file is outside this packet.')
def test_receipt_report_can_be_saved_by_existing_pipeline(db_session, monkeypatch):
    from app.services.vault import documents
    user, _, receipt_id = setup_receipt(db_session)
    monkeypatch.setattr(documents, 'file_document', lambda *args, **kwargs: SimpleNamespace())
    result = documents.save_report(db_session, user_id=user.id, member_ids=[], kind='mira_receipt',
                                   params={'id': receipt_id}, pdf=b'synthetic', title='Synthetic receipt')
    assert result.report_kind == 'mira_receipt'
