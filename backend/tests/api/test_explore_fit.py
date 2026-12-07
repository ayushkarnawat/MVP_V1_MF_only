import json
from pathlib import Path
from uuid import uuid4

from app.api.home import get_now_ist
from app.db.session import get_db
from app.main import app
from app.services.auth.session import get_data_user
from tests.fixtures.explore.synthetic_households import NOW
from tests.services.explore.test_fit import fit_data  # noqa: F401


def test_mount_requires_login(client):
    assert client.get(f"/explore/funds/{uuid4()}/portfolio-fit").status_code == 401


def test_golden_shape_and_unknown_scheme(client, db_session, fit_data):
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: fit_data[0][0][0]
    app.dependency_overrides[get_now_ist] = lambda: NOW
    try:
        response = client.get(f"/explore/funds/{fit_data[1].id}/portfolio-fit")
        assert response.status_code == 200
        payload = response.json()
        assert payload["overlap_pct"] == "54.80" and payload["partial"] is False
        for row in payload["shared_stocks"]:
            row["held_via"][0]["scheme_id"] = "00000000-0000-0000-0000-000000000001"
        golden = Path(__file__).parents[1] / "golden/explore/portfolio_fit.json"
        assert payload == json.loads(golden.read_text(encoding="utf-8"))
        assert client.get(f"/explore/funds/{uuid4()}/portfolio-fit").status_code == 404
        assert client.get(f"/explore/funds/{fit_data[1].id}/portfolio-fit?scope={fit_data[0][1][1][0].id}").status_code == 404
    finally:
        app.dependency_overrides.pop(get_data_user, None)
        app.dependency_overrides.pop(get_now_ist, None)
