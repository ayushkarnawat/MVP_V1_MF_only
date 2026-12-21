import asyncio
import importlib.util
import uuid
from datetime import date, datetime, timezone
from io import BytesIO
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pypdf import PdfWriter
from sqlalchemy import select

from app.db.session import get_db
from app.models.admin import AdminUser
from app.models.enums import SourceCasType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.stored_objects import StoredObject
from app.models.user import HouseholdMember, User
from app.models.vault import StatementPassword, StatementRequest, VaultDocument
from app.services.admin import content
from app.services.auth.session import get_data_user
from app.services.import_.crypto import hash_pan
from app.services.import_.file_storage import LocalFileStorage
from app.services.stored_objects import store

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/vault"
NOW = datetime.now(timezone.utc)


@pytest.fixture
def vault(db_session, tmp_path, monkeypatch):
    app = FastAPI()
    if importlib.util.find_spec("app.api.vault"):
        from app.api.vault import router
        app.include_router(router)
    users = [User(phone_number=f"+91910000400{i}", created_at=NOW) for i in range(2)]
    db_session.add_all(users)
    db_session.flush()
    members = [HouseholdMember(user_id=u.id, name=f"Invented {i}", created_at=NOW) for i, u in enumerate(users)]
    members[0].pan_lookup_hash = hash_pan("ABCDE1234F")
    db_session.add_all(members)
    scheme = Scheme(name="Alpha Flexi Cap", amc_name="Alpha", sebi_category="Flexi Cap")
    actor = AdminUser(name="Invented Owner", email="vault@example.test", role="owner", status="active")
    db_session.add_all([scheme, actor])
    db_session.flush()
    folios = [Folio(household_member_id=members[0].id, scheme_id=scheme.id, folio_number=str(2210+i)) for i in range(6)]
    db_session.add_all(folios)
    content.seed_consents(db_session, actor)
    from app.models.admin_modules import ContentVersion
    for row in db_session.scalars(select(ContentVersion).where(ContentVersion.key.in_(["vault_storing", "vault_forwarding"]))):
        content.approve(db_session, actor, row.id, reason="Owner approved wording")
        content.publish(db_session, actor, row.id, reason="Owner approved wording")
    db_session.commit()
    monkeypatch.setattr(store, "vault_file_storage", LocalFileStorage(str(tmp_path)))
    current = [users[0]]
    async def db():
        return db_session
    async def user():
        return current[0]
    app.dependency_overrides[get_db] = db
    app.dependency_overrides[get_data_user] = user
    def call(method, path, **kw):
        async def run():
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                return await client.request(method, "/vault"+path, **kw)
        return asyncio.run(run())
    return call, users, members, folios, current


def consent(vault):
    response = vault[0]("POST", "/consent", json={"document_type": "vault_storing", "document_version": "1"})
    assert response.status_code == 204


def upload(vault, *, data=None, **kw):
    return vault[0]("POST", "/upload", files={"file": ("statement.pdf", data or (FIXTURES / "invented_soa.pdf").read_bytes(), "application/pdf")},
                    data={"kind": "soa", "member_id": str(vault[2][0].id), "folio_id": str(vault[3][0].id), "title": "Statement", **kw})


def test_upload_of_a_cas_is_422_and_stores_nothing(vault, db_session):
    consent(vault)
    path = next((Path(__file__).resolve().parents[3] / "Docs/CAS Files/synthetic/pdfs/realistic").glob("*.pdf"))
    response = upload(vault, data=path.read_bytes(), password="MF@123")
    assert response.status_code == 422 and response.json()["detail"]["code"] == "is_cas"
    assert db_session.query(VaultDocument).count() == db_session.query(StoredObject).count() == 0


def test_read_stores_nothing(vault, db_session):
    consent(vault)
    response = vault[0]("POST", "/upload/read", files={"file": ("statement.pdf", (FIXTURES / "invented_soa.pdf").read_bytes(), "application/pdf")})
    assert response.status_code == 200
    body = response.json()
    assert body["doc_class"] == "soa" and body["via"] == "pan"
    assert body["member_id"] == str(vault[2][0].id) and body["folio_masked"] == "••••2210"
    assert db_session.query(StoredObject).count() == db_session.query(VaultDocument).count() == 0


def test_upload_over_10_mb_413(vault, db_session):
    consent(vault)
    response = upload(vault, data=b"%PDF-" + b"x" * (10 * 1024 * 1024))
    assert response.status_code == 413 and response.json()["detail"]["code"] == "too_large"
    assert db_session.query(StoredObject).count() == 0


def test_first_upload_without_consent_403(vault, db_session):
    response = upload(vault)
    assert response.status_code == 403 and response.json()["detail"]["code"] == "consent_required"
    assert db_session.query(StoredObject).count() == 0


def test_remembered_password_encrypted_never_returned(vault, db_session):
    consent(vault)
    writer = PdfWriter(clone_from=BytesIO((FIXTURES / "invented_soa.pdf").read_bytes()))
    writer.encrypt("invented-password")
    out = BytesIO()
    writer.write(out)
    response = upload(vault, data=out.getvalue(), password="invented-password", remember="true")
    assert response.status_code == 201
    row = db_session.scalar(select(StatementPassword))
    assert row is not None and "invented-password" not in row.password_enc
    assert "password" not in response.text and "invented-password" not in response.text
    doc = db_session.get(VaultDocument, uuid.UUID(response.json()["id"]))
    assert b"/Encrypt" not in store.read(db_session, doc.stored_object_id, user_id=vault[1][0].id)


def test_file_no_store_owner_only(vault):
    consent(vault)
    doc = upload(vault).json()
    response = vault[0]("GET", f'/documents/{doc["id"]}/file?download=true')
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    assert "attachment" in response.headers["content-disposition"]
    vault[4][0] = vault[1][1]
    assert vault[0]("GET", f'/documents/{doc["id"]}/file').status_code == 404


def test_assign_only_within_family(vault):
    consent(vault)
    doc = upload(vault).json()
    response = vault[0]("POST", f'/documents/{doc["id"]}/assign', json={"member_id": str(vault[2][1].id)})
    assert response.status_code == 422
    assert vault[0]("GET", "/documents").json()[0]["member_id"] == str(vault[2][0].id)


def test_by_folio_4_have_1_requested_1_missing(vault, db_session):
    from app.services.vault.documents import file_document
    for i, folio in enumerate(vault[3][:4]):
        file_document(db_session, user_id=vault[1][0].id, member_id=vault[2][0].id, folio_id=folio.id,
                      data=b"invented-"+bytes([i]), name="photo.png", mime="image/png", kind="soa", source="upload", title="SOA")
    db_session.add(StatementRequest(user_id=vault[1][0].id, member_id=vault[2][0].id, registrar="cams", folio_ids=[str(vault[3][4].id)]))
    db_session.commit()
    body = vault[0]("GET", "/by-folio").json()
    assert body["counts"] == {"have": 4, "requested": 1, "missing": 1}
    assert len(body["rows"]) == 6


@pytest.mark.parametrize("sources", [(SourceCasType.CAMS,), (SourceCasType.MFCENTRAL,), (SourceCasType.CAMS, SourceCasType.MFCENTRAL)])
def test_by_folio_same_for_cas_only_mfc_only_mixed(vault, db_session, sources):
    for source in sources:
        db_session.add(Import(household_member_id=vault[2][0].id, source_cas_type=source, status="confirmed", uploaded_at=NOW))
    db_session.commit()
    response = vault[0]("GET", "/by-folio")
    assert response.status_code == 200 and response.json()["counts"] == {"have": 0, "requested": 0, "missing": 6}


def test_no_pan_in_any_response(vault):
    consent(vault)
    assert upload(vault).status_code == 201
    for path in ("/documents", "/by-folio", "/storage"):
        response = vault[0]("GET", path)
        assert response.status_code == 200 and "ABCDE1234F" not in response.text and '"pan' not in response.text


def test_duplicates_bulk_delete_and_filters(vault):
    consent(vault)
    first = upload(vault)
    assert first.status_code == 201
    duplicate = upload(vault)
    assert duplicate.status_code == 409 and duplicate.json()["detail"]["code"] == "duplicate"
    assert len(vault[0]("GET", "/documents?view=uploaded&kind=soa&q=Statement").json()) == 1
    assert vault[0]("GET", "/documents?view=created").json() == []
    assert vault[0]("POST", "/documents/delete", json={"ids": [first.json()["id"]]}).status_code == 200
    assert vault[0]("GET", "/documents").json() == []


def test_consent_rejects_stale_version(vault):
    response = vault[0]("POST", "/consent", json={"document_type": "vault_storing", "document_version": "0"})
    assert response.status_code == 403 and response.json()["detail"]["code"] == "consent_required"


def test_upload_rules_without_http(vault, db_session):
    from fastapi import HTTPException, Request, UploadFile
    from app.api import vault as routes
    from app.models.enums import ConsentAction, ConsentPurpose
    from app.services.legal.consent import ConsentEvidence, record_consent
    from app.services.legal.registry import LegalDocument
    import hashlib
    user, member, folio = vault[1][0], vault[2][0], vault[3][0]
    data = (FIXTURES / "invented_soa.pdf").read_bytes()
    def file(raw=data):
        from starlette.datastructures import Headers
        return UploadFile(BytesIO(raw), filename="statement.pdf", headers=Headers({"content-type": "application/pdf"}))
    # Owner decision 3 (14 Dec 2026): nothing is read before the storing consent.
    with pytest.raises(HTTPException) as error:
        routes.read_upload(file(), password=None, user=user, db=db_session)
    assert error.value.status_code == 403
    def save(**kw):
        return routes.upload(file=kw.pop("file", file()), password=kw.pop("password", None), remember=kw.pop("remember", False),
                             kind="soa", member_id=member.id, folio_id=folio.id, title="Statement", period_from=None,
                             period_to=None, user=user, db=db_session)
    with pytest.raises(HTTPException) as error:
        save()
    assert error.value.status_code == 403
    request = Request({"type": "http", "headers": [], "client": ("127.0.0.1", 1234)})
    routes.give_consent(routes.ConsentIn(document_type="vault_storing", document_version="1"), request, user=user, db=db_session)
    reading = routes.read_upload(file(), password=None, user=user, db=db_session)
    assert reading.doc_class == "soa" and reading.member_id == member.id
    assert db_session.query(StoredObject).count() == 0
    with pytest.raises(HTTPException) as error:
        save(file=file(b"%PDF-"+b"x" * (10 * 1024 * 1024)))
    assert error.value.status_code == 413
    cas = next((Path(__file__).resolve().parents[3] / "Docs/CAS Files/synthetic/pdfs/realistic").glob("*.pdf")).read_bytes()
    with pytest.raises(HTTPException) as error:
        save(file=file(cas), password="MF@123")
    assert error.value.detail["code"] == "is_cas"
    assert db_session.query(StoredObject).count() == 0
    doc = save()
    assert doc.folio_masked == "••••2210" and doc.member_id == member.id
    with pytest.raises(HTTPException) as error:
        save()
    assert error.value.status_code == 409
    response = routes.document_file(doc.id, download=True, user=user, db=db_session)
    assert response.headers["cache-control"] == "no-store" and response.body == data
    with pytest.raises(HTTPException) as error:
        routes.document_file(doc.id, download=False, user=vault[1][1], db=db_session)
    assert error.value.status_code == 404
    with pytest.raises(HTTPException):
        routes.assign_document(doc.id, routes.AssignIn(member_id=vault[2][1].id), user=user, db=db_session)
    assert routes.by_folio(member_id=None, user=user, db=db_session).counts == {"have": 1, "requested": 0, "missing": 5}
    assert len(routes.get_documents(member_id=None, view="uploaded", kind="soa", fund=None, year=None, q="Statement", user=user, db=db_session)) == 1
    assert routes.get_documents(member_id=None, view="created", kind=None, fund=None, year=None, q="", user=user, db=db_session) == []
    routes.remove_documents(routes.DeleteIn(ids=[doc.id]), user=user, db=db_session)
    assert db_session.query(VaultDocument).one().deleted_at is not None


def test_password_and_request_counts_without_http(vault, db_session):
    from fastapi import UploadFile
    from starlette.datastructures import Headers
    from app.api import vault as routes
    from app.models.consent import ConsentRecord
    from app.models.enums import ConsentAction, ConsentDocumentType, ConsentPurpose
    db_session.add(ConsentRecord(user_id=vault[1][0].id, action=ConsentAction.GIVEN, purpose_code=ConsentPurpose.VAULT_STORING,
                                document_type=ConsentDocumentType.VAULT_STORING, document_version="1", document_sha256="0"*64, surface="vault", recorded_at=NOW))
    db_session.flush()
    writer = PdfWriter(clone_from=BytesIO((FIXTURES / "invented_soa.pdf").read_bytes()))
    writer.encrypt("invented-password")
    out = BytesIO()
    writer.write(out)
    doc = routes.upload(file=UploadFile(BytesIO(out.getvalue()), filename="statement.pdf", headers=Headers({"content-type":"application/pdf"})),
                        password="invented-password", remember=True, kind="soa", member_id=vault[2][0].id, folio_id=vault[3][0].id,
                        title="Statement", period_from=None, period_to=None, user=vault[1][0], db=db_session)
    assert "invented-password" not in db_session.scalar(select(StatementPassword)).password_enc
    assert "password" not in doc.model_dump_json() and "pan" not in doc.model_dump_json()
    db_session.add(StatementRequest(user_id=vault[1][0].id, member_id=vault[2][0].id, registrar="cams", folio_ids=[str(vault[3][1].id)]))
    db_session.flush()
    assert routes.by_folio(member_id=None, user=vault[1][0], db=db_session).counts == {"have": 1, "requested": 1, "missing": 4}


def test_consent_screen_reads_published_text_version_and_current_acceptance(vault):
    call = vault[0]
    response = call("GET", "/consents")
    assert response.status_code == 200
    rows = {row["document_type"]: row for row in response.json()}
    assert set(rows) == {"vault_storing", "vault_forwarding"}
    assert rows["vault_storing"]["document_version"] == "1"
    assert rows["vault_storing"]["accepted"] is False
    assert rows["vault_forwarding"]["content"] == content.VAULT_CONSENT_TEXT["vault_forwarding"]
    consent(vault)
    rows = {row["document_type"]: row for row in call("GET", "/consents").json()}
    assert rows["vault_storing"]["accepted"] is True
    assert rows["vault_forwarding"]["accepted"] is False


def test_consent_screen_never_serves_unpublished_replacement(vault, db_session):
    from app.models.admin_modules import ContentVersion
    row = db_session.scalar(select(ContentVersion).where(ContentVersion.key == "vault_forwarding"))
    row.status = "draft"
    db_session.commit()
    response = vault[0]("GET", "/consents")
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "consent_required"


def test_by_folio_exposes_real_latest_document_and_registrar(vault, monkeypatch):
    from app.api import vault as routes
    original = routes.get_setting
    monkeypatch.setattr(routes, "get_setting", lambda db, key, default=None, **kw: {"Alpha": "cams"} if key == "vault.registrar_by_amc" else original(db, key, default, **kw))
    consent(vault)
    saved = upload(vault).json()
    rows = vault[0]("GET", "/by-folio").json()["rows"]
    result = next(row for row in rows if row["folio_id"] == str(vault[3][0].id))
    assert result["registrar"] == "CAMS"
    assert result["latest_document_id"] == saved["id"]
    assert result["latest_soa"] is not None


def test_storage_consent_can_be_read_when_forwarding_content_is_unpublished(vault, db_session):
    from app.models.admin_modules import ContentVersion
    row = db_session.scalar(select(ContentVersion).where(ContentVersion.key == "vault_forwarding"))
    row.status = "draft"
    db_session.commit()
    response = vault[0]("GET", "/consents?document_type=vault_storing")
    assert response.status_code == 200
    assert [row["document_type"] for row in response.json()] == ["vault_storing"]
