from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.api.assets import router
from app.db.session import get_db
from app.services.admin import content
from app.services.auth.session import get_data_user
from app.services.legal import consent as legal_consent


@pytest.fixture
def client(monkeypatch):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=uuid4())
    monkeypatch.setattr(content, "current", lambda *args, **kwargs:
                        SimpleNamespace(version=1, body={"text": "Published notice"}))
    monkeypatch.setattr(legal_consent, "latest_state", lambda db, uid: {})
    with TestClient(app) as client:
        yield client, app


def test_consent_read_reachable_before_asset_consent(client):
    response = client[0].get("/assets/consent")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {"document_type": "asset_tracking", "document_version": "1",
                               "content": "Published notice", "accepted": False}


def test_sources_reachable_before_asset_consent(client):
    response = client[0].get("/assets/data-sources")
    assert response.status_code == 200
    assert len(response.json()) == 6


@pytest.mark.parametrize("path", ["/assets/consent", "/assets/data-sources"])
def test_support_routes_respect_data_user_gate(client, path):
    def refuse():
        raise HTTPException(403, detail={"code": "reconsent_required"})
    client[1].dependency_overrides[get_data_user] = refuse
    assert client[0].get(path).json() == {"detail": {"code": "reconsent_required"}}


def test_give_and_withdraw_record_against_published_notice(client, monkeypatch):
    from app.models.enums import ConsentAction, ConsentDocumentType
    from app.services.assets import privacy

    recorded, erased = [], []
    monkeypatch.setattr(legal_consent, "record_consent", lambda db, **kw: recorded.append(kw))
    monkeypatch.setattr(privacy, "delete_for_user", lambda db, uid: erased.append(uid))
    app = client[1]
    app.dependency_overrides[get_db] = lambda: SimpleNamespace(commit=lambda: None)
    c = client[0]
    assert c.post("/assets/consent").status_code == 204
    assert recorded[-1]["action"] == ConsentAction.GIVEN
    assert recorded[-1]["documents"][0].document_type == ConsentDocumentType.ASSET_TRACKING
    assert recorded[-1]["documents"][0].version == "1"
    assert erased == []
    assert c.delete("/assets/consent").status_code == 204
    assert recorded[-1]["action"] == ConsentAction.WITHDRAWN
    assert len(erased) == 1
