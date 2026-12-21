import importlib
import importlib.util
import uuid
from datetime import date, datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.models.contacts import Contact, EscalationEntry, IntermediaryRegister
from app.models.enums import ArnStatus, AuthIdentityProvider
from app.models.folio import Folio
from app.models.reference import ArnDirectory, Scheme
from app.models.user import HouseholdMember, User
from app.services.auth.session import create_session, get_data_user

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)
PATHS = [
    ("GET", "/contacts/suggestions/grouped"),
    ("GET", "/contacts"), ("POST", "/contacts"), ("PATCH", "/contacts/{contact_id}"), ("DELETE", "/contacts/{contact_id}"),
    ("GET", "/contacts/suggestions"), ("POST", "/contacts/suggestions/dismiss"), ("POST", "/contacts/from-arn/{arn}"),
    ("GET", "/contacts/lookup"), ("GET", "/contacts/{contact_id}/email-draft"), ("GET", "/contacts/fund-houses"),
    ("GET", "/contacts/link-targets"), ("GET", "/contacts/link-targets/{contact_id}"), ("GET", "/escalation-directory"),
]


def _app():
    app = FastAPI()
    if importlib.util.find_spec("app.api.contacts") is not None:
        app.include_router(importlib.import_module("app.api.contacts").router)
    return app


def test_route_contract_uses_data_user():
    paths = _app().openapi()["paths"]
    assert {(method.upper(), path) for path, operations in paths.items() for method in operations} == set(PATHS)
    routes = [route for route in importlib.import_module("app.api.contacts").router.routes if isinstance(route, APIRoute)]
    assert {(method, route.path) for route in routes for method in route.methods} == set(PATHS)
    assert all(any(dependency.call is get_data_user for dependency in route.dependant.dependencies) for route in routes)


def test_grouped_suggestions_route_uses_member_scope(api, db_session, family):
    owner, _, member, foreign, headers = family
    scheme = Scheme(name="Alpha Fund", amc_name="Alpha MF", sebi_category="Equity")
    db_session.add(scheme)
    db_session.flush()
    db_session.add(Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number="SYN-1"))
    db_session.commit()
    response = api.get("/contacts/suggestions/grouped", headers=headers, params={"member_id": str(member.id)})
    assert response.status_code == 200
    groups = response.json()["groups"]
    assert [group["key"] for group in groups] == ["distributors", "houses", "regulators"]
    assert [item["name"] for item in groups[1]["items"]] == ["Alpha MF"]
    assert api.get("/contacts/suggestions/grouped", headers=headers,
        params={"member_id": str(foreign.id)}).status_code == 422
    assert api.get("/contacts/suggestions/grouped").status_code == 401


@pytest.fixture
def api(db_session):
    app = _app()
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as client:
        yield client


@pytest.fixture
def family(db_session):
    owner = User(phone_number="9000000001", created_at=NOW)
    other = User(phone_number="9000000002", created_at=NOW)
    db_session.add_all([owner, other])
    db_session.flush()
    member = HouseholdMember(user_id=owner.id, name="Priya", created_at=NOW)
    foreign = HouseholdMember(user_id=other.id, name="Asha", created_at=NOW)
    db_session.add_all([member, foreign])
    db_session.commit()
    _, token = create_session(db_session, owner.id, AuthIdentityProvider.PHONE_OTP)
    return owner, other, member, foreign, {"Authorization": f"Bearer {token}"}


def test_crud_round_trip(api, db_session, family):
    _, _, member, _, headers = family
    created = api.post("/contacts", headers=headers, json={
        "role": "ca", "name": "Anita Kulkarni", "household_member_id": str(member.id),
        "phone": "9000000001", "email": "anita@alpha.example",
    })
    assert created.status_code == 201
    body = created.json()
    assert body["member_name"] == "Priya" and body["whatsapp"] == "919000000001"
    assert body["source"] == "manual" and body["escalation"] == []
    assert not any("encrypted" in key or "hash" in key for key in body)
    assert api.get("/contacts", headers=headers, params={"member_id": str(member.id)}).json() == [body]
    updated = api.patch(f'/contacts/{body["id"]}', headers=headers, json={
        "role": "ca", "name": "Anita Updated", "email": None,
    })
    assert updated.status_code == 200 and updated.json()["name"] == "Anita Updated"
    assert updated.json()["email"] is None and updated.json()["phone"] == "9000000001"
    deleted = api.delete(f'/contacts/{body["id"]}', headers=headers)
    assert deleted.status_code == 204 and deleted.content == b""
    assert api.get("/contacts", headers=headers).json() == []
    assert db_session.get(Contact, uuid.UUID(body["id"])).deleted_at is not None


def test_other_users_contact_is_404(api, db_session, family):
    _, other, _, _, headers = family
    row = Contact(user_id=other.id, role="ca", name="Private")
    db_session.add(row)
    db_session.commit()
    assert api.patch(f"/contacts/{row.id}", headers=headers, json={"role": "ca", "name": "Changed"}).status_code == 404
    assert api.delete(f"/contacts/{row.id}", headers=headers).status_code == 404
    assert api.get(f"/contacts/link-targets/{row.id}", headers=headers).status_code == 404
    assert api.get("/contacts", headers=headers).json() == []


@pytest.mark.parametrize(("method", "path"), PATHS)
def test_unauthenticated_is_401(api, method, path):
    path = path.replace("{contact_id}", str(uuid.uuid4())).replace("{arn}", "ARN-112233")
    response = api.request(method, path, json={"role": "ca", "name": "Anita", "arns": []} if method in ("POST", "PATCH") else None)
    assert response.status_code == 401


@pytest.mark.parametrize("params", [{}, {"reg": " "}, {"q": " "}])
def test_lookup_needs_reg_or_q_422(api, family, params):
    assert api.get("/contacts/lookup", headers=family[-1], params=params).status_code == 422


def test_lookup_registration_and_name_use_cached_register(api, db_session, family):
    db_session.add(IntermediaryRegister(reg_no="INA000012345", kind="ria", name="Example Adviser", synced_at=NOW))
    db_session.commit()
    by_reg = api.get("/contacts/lookup", params={"reg": "ina000012345"}, headers=family[-1])
    assert by_reg.status_code == 200 and by_reg.json()["status"] == "found"
    assert by_reg.json()["fields"]["name"] == "Example Adviser"
    by_name = api.get("/contacts/lookup", params={"q": "Example"}, headers=family[-1])
    assert by_name.status_code == 200 and len(by_name.json()) == 1


def test_foreign_member_is_422(api, family):
    _, _, _, foreign, headers = family
    response = api.post("/contacts", headers=headers, json={"role": "ca", "name": "Anita", "household_member_id": str(foreign.id)})
    assert response.status_code == 422 and response.json()["detail"]["code"] == "member_not_yours"
    assert api.get("/contacts", headers=headers, params={"member_id": str(foreign.id)}).status_code == 422


def test_link_reader_retains_removed_target(api, family):
    headers = family[-1]
    contact = api.post("/contacts", headers=headers, json={"role": "ca", "name": "Anita"}).json()
    targets = api.get("/contacts/link-targets", headers=headers, params={"q": "anita"}).json()
    assert len(targets) == 1 and targets[0]["removed"] is False
    api.delete(f'/contacts/{contact["id"]}', headers=headers)
    assert api.get("/contacts/link-targets", headers=headers).json() == []
    target = api.get(f'/contacts/link-targets/{contact["id"]}', headers=headers)
    assert target.status_code == 200 and target.json()["removed"] is True


def test_escalation_directory_lists_verified_only(api, db_session, family):
    for name, status, verified_on, email in (
        ("Verified Bank", "verified", NOW.date(), "verified@bank.example"),
        ("Changed Bank", "changed", NOW.date(), "old@bank.example"),
        ("Draft Bank", "draft", None, "draft@bank.example"),
        ("Unverified Bank", "verified", None, "unverified@bank.example"),
    ):
        db_session.add(EscalationEntry(kind="bank", ref_key=name, name=name, status=status, verified_on=verified_on,
                                      email=email, source_url="https://bank.example/help", fetched_value={"email": "candidate@bank.example"}))
    db_session.commit()
    response = api.get("/escalation-directory", headers=family[-1], params={"kind": "bank"})
    assert response.status_code == 200
    assert [row["name"] for row in response.json()] == ["Changed Bank", "Verified Bank"]
    assert response.json()[0]["email"] == "old@bank.example"
    assert "candidate@bank.example" not in response.text and "fetched_value" not in response.text
    assert api.get("/escalation-directory", headers=family[-1], params={"kind": "amc"}).json() == []


def _held_folio(db, member):
    scheme = Scheme(name="Alpha Fund", amc_name="Alpha MF", sebi_category="Equity")
    db.add(scheme)
    db.flush()
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number="SYN-C3-001", arn_code="ARN-112233")
    db.add_all([folio, ArnDirectory(arn_code="ARN-112233", distributor_name="Example Distributor", status=ArnStatus.ACTIVE, details_checked_at=NOW)])
    db.commit()


def test_from_arn_saves_no_contact(api, db_session, family):
    _, _, member, _, headers = family
    _held_folio(db_session, member)
    response = api.post("/contacts/from-arn/ARN-112233", headers=headers)
    assert response.status_code == 200 and response.json()["registration_id"] == "ARN-112233"
    assert response.json()["name"] == "Example Distributor" and db_session.query(Contact).count() == 0


def test_suggestions_route_uses_member_scope(api, db_session, family):
    _, _, member, _, headers = family
    _held_folio(db_session, member)
    response = api.get("/contacts/suggestions", headers=headers, params={"member_id": str(member.id)})
    assert response.status_code == 200 and [row["arn"] for row in response.json()] == ["ARN-112233"]


def test_suggestion_dismissal_persists_for_owner(api, db_session, family):
    owner, other, *_ = family
    response = api.post("/contacts/suggestions/dismiss", headers=family[-1], json={"arns": ["ARN-112233"]})
    assert response.status_code == 204
    db_session.expire_all()
    assert db_session.get(User, owner.id).contact_suggestions_dismissed == ["ARN-112233"]
    assert db_session.get(User, other.id).contact_suggestions_dismissed == []


def test_email_draft_route_uses_only_owners_folios(api, db_session, family):
    _, _, member, _, headers = family
    _held_folio(db_session, member)
    contact = api.post("/contacts", headers=headers, json={"role": "mf_distributor", "name": "Example Distributor", "registration_id": "ARN-112233", "email": "contact@alpha.example"}).json()
    response = api.get(f'/contacts/{contact["id"]}/email-draft', headers=headers)
    assert response.status_code == 200
    assert response.json() == {"to": "contact@alpha.example", "contact_name": "Example Distributor", "folios": [["Alpha Fund", "SYN-C3-001"]]}


def test_fund_houses_route_uses_verified_held_amcs(api, db_session, family):
    _, _, member, _, headers = family
    _held_folio(db_session, member)
    db_session.add(EscalationEntry(kind="amc", ref_key="Alpha MF", name="Alpha MF", email="help@alpha.example",
                                  source_url="https://alpha.example/help", status="verified", verified_on=date(2026, 11, 1)))
    db_session.commit()
    response = api.get("/contacts/fund-houses", headers=headers, params={"member_id": str(member.id)})
    assert response.status_code == 200 and [row["name"] for row in response.json()] == ["Alpha MF"]


@pytest.mark.parametrize("method", ["POST", "PATCH"])
def test_unknown_escalation_id_is_422_without_changing_contact(api, db_session, family, method):
    headers = family[-1]
    path = "/contacts"
    if method == "PATCH":
        created = api.post(path, headers=headers, json={"role": "ca", "name": "Original"}).json()
        path += f'/{created["id"]}'
    response = api.request(method, path, headers=headers, json={
        "role": "ca", "name": "Changed", "escalation_id": str(uuid.uuid4()),
    })
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_escalation_id"
    rows = api.get("/contacts", headers=headers)
    assert rows.status_code == 200
    assert [row["name"] for row in rows.json()] == (["Original"] if method == "PATCH" else [])


@pytest.mark.parametrize("count,status", [(500, 204), (501, 422)])
def test_dismissed_suggestions_list_is_bounded(api, family, count, status):
    response = api.post("/contacts/suggestions/dismiss", headers=family[-1],
                        json={"arns": ["ARN-112233"] * count})
    assert response.status_code == status
