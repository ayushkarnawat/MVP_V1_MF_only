import hashlib
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, Response

from app.api.explore_fit_consent import _published_document, get_fit_consent
from app.models.admin_modules import ContentVersion
from app.services.explore.fit import portfolio_fit
from tests.fixtures.explore.synthetic_households import NOW
from tests.services.explore.test_fit import fit_data  # noqa: F401


def test_consent_text_strips_double_asterisks(monkeypatch):
    text = "**Example consent**\n* **Use**: stored holdings"
    monkeypatch.setattr("app.api.explore_fit_consent.content.current", lambda *a, **k:
                        SimpleNamespace(body={"text": text}, version=1))
    doc = _published_document(None, datetime(2026, 12, 16, tzinfo=timezone.utc))
    assert doc.content == "Example consent\n* Use: stored holdings"
    assert doc.sha256 == hashlib.sha256(text.encode()).hexdigest()


def test_draft_consent_returns_consent_required(db_session, fit_data):
    db_session.query(ContentVersion).filter_by(key="explore_portfolio_fit").one().status = "draft"
    db_session.flush()
    user, candidate = fit_data[0][0][0], fit_data[1]
    with pytest.raises(HTTPException) as error:
        get_fit_consent(Response(), user, db_session, NOW)
    assert error.value.status_code == 403
    assert error.value.detail == {"code": "consent_required"}
    assert portfolio_fit(db_session, user.id, candidate.id, "family", now=NOW).reason == "consent_required"


def test_published_not_accepted_returns_consent_card(db_session, fit_data):
    user, candidate = fit_data[0][0][0], fit_data[1]
    old = db_session.query(ContentVersion).filter_by(key="explore_portfolio_fit").one()
    db_session.add(ContentVersion(
        kind="consent", key=old.key, version=2, body=old.body, status="published",
        effective_from=NOW.date(), created_by=old.created_by, approved_by=old.approved_by, published_at=NOW,
    ))
    db_session.flush()
    result = get_fit_consent(Response(), user, db_session, NOW)
    assert result.accepted is False
    assert result.document_version == "2"
    assert result.content
    assert portfolio_fit(db_session, user.id, candidate.id, "family", now=NOW).reason == "consent_required"


def test_accepted_returns_fit(db_session, fit_data):
    user, candidate = fit_data[0][0][0], fit_data[1]
    assert get_fit_consent(Response(), user, db_session, NOW).accepted is True
    assert portfolio_fit(db_session, user.id, candidate.id, "family", now=NOW).overlap_pct == Decimal("54.8")
