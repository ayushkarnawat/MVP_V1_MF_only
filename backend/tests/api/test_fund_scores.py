import json
from types import SimpleNamespace

import pytest

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.reference import FundScoreV2
from app.services.auth.session import get_data_user
from tests.services.analytics.scorer_v2.test_held_funds import GOLDEN, MEMBER, USER, portfolio
from tests.services.explore.test_score_card import NOW


@pytest.fixture
def authenticated(client, portfolio):
    from app.main import app
    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=USER)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    app.dependency_overrides[get_db] = lambda: portfolio
    yield client
    app.dependency_overrides.clear()
    app.dependency_overrides.update(previous)


def test_route_mounted_401_without_login(client):
    assert client.get("/analytics/fund-scores").status_code == 401


def test_fund_scores_golden(authenticated):
    response = authenticated.get("/analytics/fund-scores")
    assert response.status_code == 200
    assert response.json() == json.loads((GOLDEN / "fund_scores.json").read_text())
    assert authenticated.get(f"/analytics/fund-scores?scope={MEMBER}").json()["counts"]["total"] == 5


def test_explore_score_route_uses_visibility(authenticated, portfolio):
    portfolio.query(FundScoreV2).delete()
    portfolio.flush()
    for path in (f"/explore/funds/{MEMBER}/score", "/explore/score/methodology", "/analytics/fund-scores"):
        response = authenticated.get(path)
        assert response.status_code == 200
        assert response.json() == json.loads((GOLDEN / "fund_scores_hidden.json").read_text())
