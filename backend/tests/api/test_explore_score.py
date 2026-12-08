import json
from inspect import iscoroutinefunction
from types import SimpleNamespace

import pytest

from app.api.home import get_now_ist
from app.db.session import get_db
from app.services.auth.session import get_data_user
from tests.services.explore.test_score_card import GOLDEN, NOW, SID, UID, fund, setting


@pytest.fixture
def authenticated(client, fund):
    from app.main import app
    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UID)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    app.dependency_overrides[get_db] = lambda: fund
    yield client
    app.dependency_overrides.clear()
    app.dependency_overrides.update(previous)


@pytest.mark.parametrize("path", [f"/explore/funds/{SID}/score", "/explore/score/methodology"])
def test_mount_requires_login(client, path):
    assert client.get(path).status_code == 401


def test_authenticated_golden_and_unknown(authenticated):
    response = authenticated.get(f"/explore/funds/{SID}/score")
    assert response.status_code == 200
    assert response.json() == json.loads(GOLDEN.read_text())
    response = authenticated.get(f"/explore/funds/{UID}/score")
    assert response.status_code == 404 and response.json()["detail"] == "Scheme not found."


def test_score_off_is_200(authenticated, fund):
    setting(fund, "explore.score_visible", False)
    response = authenticated.get(f"/explore/funds/{SID}/score")
    assert response.status_code == 200
    assert response.json() == {"status": "unavailable", "reason": "score_off"}


def test_methodology_route_ready_and_missing(authenticated, tmp_path, monkeypatch):
    from app.services.explore import methodology
    path = tmp_path / "methodology.md"
    monkeypatch.setattr(methodology, "METHODOLOGY_PATH", path)
    response = authenticated.get("/explore/score/methodology")
    assert response.status_code == 200
    assert response.json() == {"status": "unavailable", "reason": "methodology_missing"}
    path.write_text("## Seven inputs\nPlain text.\n", encoding="utf-8")
    response = authenticated.get("/explore/score/methodology")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "methodology_version": "2.0", "sections": [
        {"key": "seven_inputs", "title": "Seven inputs", "paragraphs": ["Plain text."]}]}
    path.write_text("No sections", encoding="utf-8")
    assert authenticated.get("/explore/score/methodology").json() == {
        "status": "unavailable", "reason": "methodology_missing"}


def test_methodology_hidden_while_score_off(authenticated, fund, tmp_path, monkeypatch):
    # Owner decision 8 Dec: the methodology page follows the score card's switch.
    from app.services.explore import methodology
    path = tmp_path / "methodology.md"
    path.write_text("## Seven inputs\nPlain text.\n", encoding="utf-8")
    monkeypatch.setattr(methodology, "METHODOLOGY_PATH", path)
    setting(fund, "explore.score_visible", False)
    response = authenticated.get("/explore/score/methodology")
    assert response.status_code == 200
    assert response.json() == {"status": "unavailable", "reason": "score_off"}


def test_sync_routes(fund):
    from app.api.explore_score import get_score, get_methodology
    assert not iscoroutinefunction(get_score)
    assert not iscoroutinefunction(get_methodology)
    assert get_methodology(SimpleNamespace(id=UID), fund, NOW).status in {"ready", "unavailable"}
    assert get_score(SID, SimpleNamespace(id=UID), fund, NOW).model_dump(mode="json") == json.loads(GOLDEN.read_text())
