from app.api.vault import router
from tests.api.test_vault_documents_routes import vault


def test_request_routes_registered():
    routes = {(r.path, method) for r in router.routes for method in r.methods}
    assert {("/vault/request-plan", "GET"), ("/vault/requests", "POST"),
            ("/vault/requests", "GET"), ("/vault/requests/{request_id}", "DELETE")} <= routes


def test_request_routes_owner_only(vault):
    call, users, members, folios, current = vault
    response = call("GET", "/request-plan", params={"member_id": str(members[0].id)})
    assert response.status_code == 200
    response = call("POST", "/requests", json={"member_id": str(members[0].id), "registrar": "cams",
        "folio_ids": [str(folios[0].id)]})
    assert response.status_code == 201
    request_id = response.json()["id"]
    assert len(call("GET", "/requests?open=1").json()) == 1
    current[0] = users[1]
    assert call("GET", "/requests?open=1").json() == []
    assert call("DELETE", f"/requests/{request_id}").status_code == 404
    current[0] = users[0]
    assert call("DELETE", f"/requests/{request_id}").status_code == 204
    assert call("GET", "/requests?open=1").json() == []
