import json
from types import SimpleNamespace
from uuid import UUID

import pytest

from app.db.session import get_db
from app.services.auth.session import get_data_user
from app.services.explore import lists
from tests.services.explore.test_x2_list_gaps import (
    NOW, USER, GOLDEN, add, seed_variants, seed_categories_held,
)
from tests.services.explore.test_x2_watchlist_held import (
    NOW as WATCH_NOW, UID, SID, watch_db, purchase,
)


@pytest.fixture
def gap_client(client, db_session):
    from app.main import app
    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=USER)
    app.dependency_overrides[lists.utc_now] = lambda: NOW
    try:
        yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_category_search_requires_login(client):
    assert client.get("/explore/categories/flexi_cap/funds?q=ex").status_code == 401


@pytest.mark.parametrize("q", ["a", "a" * 61, ""])
def test_category_search_validation(gap_client, q):
    assert gap_client.get("/explore/categories/flexi_cap/funds", params={"q": q}).status_code == 422


def test_category_search_counts_matches(gap_client, db_session):
    add(db_session, 1)
    add(db_session, 2, name="Other Fund")
    response = gap_client.get("/explore/categories/flexi_cap/funds?q=ex")
    assert response.status_code == 200
    assert response.json()["total"] == len(response.json()["rows"]) == 1


@pytest.mark.parametrize("golden,path", [("category_funds_variants", "/explore/categories/flexi_cap/funds"),
    ("categories_held", "/explore/categories")])
def test_new_list_goldens(gap_client, db_session, monkeypatch, golden, path):
    if golden == "category_funds_variants":
        seed_variants(db_session)
        held = {UUID(int=2)}
    else:
        seed_categories_held(db_session)
        held = {UUID(int=n) for n in (1, 2, 3)}
    monkeypatch.setattr(lists, "held_scheme_ids", lambda *a: frozenset(held))
    response = gap_client.get(path)
    assert response.status_code == 200
    assert response.json() == json.loads((GOLDEN / f"{golden}.json").read_text())


def test_watchlist_held_golden_and_scope(client, watch_db):
    from app.main import app
    from app.api.home import get_now_ist
    previous = dict(app.dependency_overrides)
    members = purchase(watch_db)
    app.dependency_overrides[get_db] = lambda: watch_db
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UID)
    app.dependency_overrides[get_now_ist] = lambda: WATCH_NOW
    try:
        response = client.get("/explore/watchlist")
        assert response.status_code == 200
        assert response.json() == json.loads((GOLDEN / "watchlist_held.json").read_text())
        response = client.get("/explore/watchlist", params={"scope": str(members[1].id)})
        assert response.status_code == 200 and response.json()["rows"][0]["held"] is False
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)
