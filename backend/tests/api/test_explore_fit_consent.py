from datetime import timedelta

import pytest

from app.api.home import get_now_ist
from app.db.session import get_db
from app.main import app
from app.services.auth.session import get_data_user
from app.services.explore.fit import portfolio_fit
from tests.fixtures.explore.synthetic_households import NOW
from tests.services.explore.test_fit import fit_data  # noqa: F401

PATH = "/explore/portfolio-fit/consent"


@pytest.mark.parametrize("method", ["get", "post"])
def test_consent_mount_requires_login(client, method):
    response = client.get(PATH) if method == "get" else client.post(PATH, json={"action": "give"})
    assert response.status_code == 401


def test_http_give_withdraw_and_user_isolation(client, db_session, fit_data):
    user = fit_data[0][0][0]
    now = NOW + timedelta(seconds=1)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: user
    app.dependency_overrides[get_now_ist] = lambda: now
    try:
        assert client.post(PATH, json={"action": "withdraw"}).status_code == 204
        assert not client.get(PATH).json()["accepted"]
        now += timedelta(seconds=1)
        response = client.post(PATH, json={"action": "give"})
        assert response.status_code == 204 and response.content == b""
        assert client.get(PATH).json()["accepted"]
        assert client.get(PATH).headers["cache-control"] == "no-store"
        assert portfolio_fit(db_session, user.id, fit_data[1].id, "family", now=now).overlap_pct > 0
        now += timedelta(seconds=1)
        assert client.post(PATH, json={"action": "withdraw"}).status_code == 204
        assert portfolio_fit(db_session, user.id, fit_data[1].id, "family", now=now).reason == "consent_required"
        app.dependency_overrides[get_data_user] = lambda: fit_data[0][1][0]
        assert client.post(PATH, json={"action": "give"}).status_code == 204
        app.dependency_overrides[get_data_user] = lambda: user
        assert not client.get(PATH).json()["accepted"]
        assert portfolio_fit(db_session, user.id, fit_data[1].id, "family", now=now).reason == "consent_required"
        assert client.post(PATH, json={"action": "invalid"}).status_code == 422
    finally:
        app.dependency_overrides.pop(get_data_user, None)
        app.dependency_overrides.pop(get_now_ist, None)
