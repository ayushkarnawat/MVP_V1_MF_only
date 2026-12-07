import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore import lists
from tests.services.explore.test_category_explainers import NOW, USER, add


def test_endpoint_includes_explainer(db_session):
    add(db_session, 1)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: User(id=USER)
    app.dependency_overrides[lists.utc_now] = lambda: NOW
    try:
        client = TestClient(app)
        response = client.get('/explore/categories/flexi_cap/funds')
        assert response.status_code == 200
        payload = response.json()
        golden = json.loads((Path(__file__).resolve().parents[1] / 'golden/explore/category_funds.json').read_text())
        assert payload.keys() == golden.keys()
        assert payload['explainer'] == golden['explainer']
        assert payload['explainer']['key'] == 'flexi-cap'
        amc = client.get('/explore/amcs/example_mutual_fund/funds')
        assert amc.status_code == 200 and 'explainer' not in amc.json()
    finally:
        app.dependency_overrides.clear()
