import hashlib
from datetime import timedelta
from decimal import Decimal

import pytest
from fastapi import HTTPException, Request, Response

from app.models.admin_modules import ContentVersion
from app.models.consent import ConsentRecord
from app.models.enums import ConsentAction, ConsentPurpose
from app.services.explore.fit import portfolio_fit
from tests.fixtures.explore.synthetic_households import APPROVED_TEXT, NOW
from tests.services.explore.test_fit import fit_data  # noqa: F401


def request():
    return Request({"type": "http", "headers": [(b"user-agent", b"example-client")],
                    "client": ("203.0.113.42", 1234)})


def withdraw_existing(db, data):
    from app.api.explore_fit_consent import FitConsentIn, change_fit_consent
    user = data[0][0][0]
    response = change_fit_consent(FitConsentIn(action="withdraw"), request(), user, db, NOW + timedelta(seconds=1))
    assert response.status_code == 204
    return user


def test_give_then_withdraw_appends_and_locks_fit(db_session, fit_data):
    from app.api.explore_fit_consent import FitConsentIn, change_fit_consent, get_fit_consent
    user = withdraw_existing(db_session, fit_data)
    when = NOW + timedelta(seconds=2)
    assert portfolio_fit(db_session, user.id, fit_data[1].id, "family", now=when).reason == "consent_required"
    before = db_session.query(ConsentRecord).count()
    response = change_fit_consent(FitConsentIn(action="give"), request(), user, db_session, when)
    assert response.status_code == 204 and response.body == b""
    assert portfolio_fit(db_session, user.id, fit_data[1].id, "family", now=when).overlap_pct == Decimal("54.8")
    http_response = Response()
    state = get_fit_consent(http_response, user, db_session, when)
    assert state.model_dump() == {"document_type": "explore_portfolio_fit", "document_version": "1", "content": APPROVED_TEXT.replace("**", ""), "accepted": True}
    assert http_response.headers["Cache-Control"] == "no-store"
    change_fit_consent(FitConsentIn(action="withdraw"), request(), user, db_session, when + timedelta(seconds=1))
    assert portfolio_fit(db_session, user.id, fit_data[1].id, "family", now=when + timedelta(seconds=1)).reason == "consent_required"
    assert not get_fit_consent(Response(), user, db_session, when).accepted
    assert db_session.query(ConsentRecord).count() == before + 2
    rows = db_session.query(ConsentRecord).filter_by(user_id=user.id, purpose_code=ConsentPurpose.EXPLORE_PORTFOLIO_FIT).order_by(ConsentRecord.recorded_at).all()
    assert [row.action for row in rows] == [ConsentAction.GIVEN, ConsentAction.WITHDRAWN, ConsentAction.GIVEN, ConsentAction.WITHDRAWN]
    for row in rows[-2:]:
        assert row.document_version == "1"
        assert row.document_sha256 == hashlib.sha256(APPROVED_TEXT.encode()).hexdigest()
        assert row.ip_truncated == "203.0.113.0" and row.user_agent == "example-client"
        assert row.surface == "explore"


def test_another_users_consent_never_unlocks_mine(db_session, fit_data):
    from app.api.explore_fit_consent import FitConsentIn, change_fit_consent, get_fit_consent
    user = withdraw_existing(db_session, fit_data)
    other = fit_data[0][1][0]
    when = NOW + timedelta(seconds=2)
    change_fit_consent(FitConsentIn(action="give"), request(), other, db_session, when)
    assert get_fit_consent(Response(), other, db_session, when).accepted
    assert not get_fit_consent(Response(), user, db_session, when).accepted
    assert portfolio_fit(db_session, user.id, fit_data[1].id, "family", now=when).reason == "consent_required"


@pytest.mark.parametrize("action", ["give", "withdraw"])
def test_no_published_wording_never_records_consent(db_session, fit_data, action):
    from app.api.explore_fit_consent import FitConsentIn, change_fit_consent, get_fit_consent
    doc = db_session.query(ContentVersion).filter_by(key="explore_portfolio_fit").one()
    doc.status = "draft"
    db_session.flush()
    before = db_session.query(ConsentRecord).count()
    with pytest.raises(HTTPException) as error:
        change_fit_consent(FitConsentIn(action=action), request(), fit_data[0][0][0], db_session, NOW)
    assert error.value.status_code == 403
    with pytest.raises(HTTPException):
        get_fit_consent(Response(), fit_data[0][0][0], db_session, NOW)
    assert db_session.query(ConsentRecord).count() == before


def test_new_version_requires_new_consent_and_records_new_hash(db_session, fit_data):
    from app.api.explore_fit_consent import FitConsentIn, change_fit_consent, get_fit_consent
    old = db_session.query(ContentVersion).filter_by(key="explore_portfolio_fit").one()
    newer = ContentVersion(kind="consent", key=old.key, version=2, body={"text": "Example approved updated wording"}, status="published", effective_from=NOW.date(), created_by=old.created_by, approved_by=old.approved_by, published_at=NOW)
    db_session.add(newer)
    db_session.flush()
    user = fit_data[0][0][0]
    assert not get_fit_consent(Response(), user, db_session, NOW).accepted
    change_fit_consent(FitConsentIn(action="give"), request(), user, db_session, NOW + timedelta(seconds=1))
    assert get_fit_consent(Response(), user, db_session, NOW).accepted
    row = db_session.query(ConsentRecord).filter_by(user_id=user.id).order_by(ConsentRecord.recorded_at.desc()).first()
    assert row.document_version == "2"
    assert row.document_sha256 == hashlib.sha256(newer.body["text"].encode()).hexdigest()


def test_admin_has_readable_fit_consent_label():
    from app.api.admin.content import DISPLAY_NAMES
    assert DISPLAY_NAMES["explore_portfolio_fit"] == "Explore: fit with your portfolio"
