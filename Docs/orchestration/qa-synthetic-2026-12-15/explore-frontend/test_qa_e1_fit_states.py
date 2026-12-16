"""QA E1: states of the Explore fit consent. Invented data only (reuses repo synthetic fixture)."""
from datetime import timedelta
import pytest
from fastapi import HTTPException, Request, Response
from app.models.admin_modules import ContentVersion
from app.services.explore.fit import portfolio_fit
from tests.fixtures.explore.synthetic_households import NOW
from tests.services.explore.test_fit import fit_data  # noqa: F401
from tests.services.explore.test_fit_consent import withdraw_existing, request


def test_draft_text_consent_endpoint_403(db_session, fit_data):
    from app.api.explore_fit_consent import get_fit_consent
    user = fit_data[0][0][0]
    db_session.query(ContentVersion).filter_by(key="explore_portfolio_fit").one().status = "draft"
    db_session.flush()
    with pytest.raises(HTTPException) as e:   # frontend getFitConsent() fails -> "Couldn't load"
        get_fit_consent(Response(), user, db_session, NOW)
    assert e.value.status_code == 403 and e.value.detail == {"code": "consent_required"}


def test_published_but_not_accepted_returns_accepted_false(db_session, fit_data):
    from app.api.explore_fit_consent import get_fit_consent
    user = withdraw_existing(db_session, fit_data)
    when = NOW + timedelta(seconds=2)
    assert get_fit_consent(Response(), user, db_session, when).accepted is False  # consent card, not error
    assert portfolio_fit(db_session, user.id, fit_data[1].id, "family", now=when).reason == "consent_required"


def test_published_and_accepted_returns_fit(db_session, fit_data):
    from app.api.explore_fit_consent import FitConsentIn, change_fit_consent, get_fit_consent
    user = withdraw_existing(db_session, fit_data)
    when = NOW + timedelta(seconds=2)
    change_fit_consent(FitConsentIn(action="give"), request(), user, db_session, when)
    assert get_fit_consent(Response(), user, db_session, when).accepted is True
    r = portfolio_fit(db_session, user.id, fit_data[1].id, "family", now=when)
    from decimal import Decimal; assert r.overlap_pct == Decimal("54.8")
