import uuid

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.home import get_now_ist
from app.api.journal import router
from app.db.session import get_db
from app.models.journal import JournalNote
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.journal.notes import NoteChanges, update_note
from tests.services.events.test_worth_noting import account, event
from tests.services.journal.test_attachments import PDF, storage
from tests.services.journal.test_links import NOW, linked_note, portfolio


@pytest.fixture
def api(db_session, portfolio):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: db_session.get(User, portfolio.user_id)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    with TestClient(app) as client:
        yield client


def payload(portfolio, **changes):
    body = dict(member_id=str(portfolio.member_id), type_key="fund_note", title="Why Alpha",
        body_doc={"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "My view"}]}]},
        links=[{"kind": "scheme", "target_id": str(portfolio.scheme_id)}])
    body.update(changes)
    return body


def test_create_then_stale_put_409(api, db_session, portfolio):
    response = api.post("/journal/notes", json=payload(portfolio))
    assert response.status_code == 201
    saved = response.json()
    assert saved["version"] == 1 and saved["body_doc"]["type"] == "doc"
    path = f"/journal/notes/{saved['id']}"
    assert api.put(path, json={"expected_version": 1, "title": "Newer"}).json()["version"] == 2
    stale = api.put(path, json={"expected_version": 1, "title": "Stale"})
    assert stale.status_code == 409 and stale.json()["code"] == "stale"
    assert stale.json()["current"]["title"] == "Newer" and stale.json()["current"]["version"] == 2
    assert stale.json()["current"]["links"] == saved["links"]
    assert api.get(path).json()["title"] == "Newer"


@pytest.mark.parametrize("body", ["<script>alert(1)</script>", {"type": "doc", "content": [{"type": "script"}]}])
def test_html_body_rejected(api, portfolio, body):
    response = api.post("/journal/notes", json=payload(portfolio, body_doc=body))
    assert response.status_code == 422
    if isinstance(body, dict):
        assert response.json()["code"] == "unsafe_doc"


def test_empty_note_422(api, portfolio):
    response = api.post("/journal/notes", json=payload(portfolio, title="", body_doc={"type": "doc", "content": [{"type": "paragraph"}]}))
    assert response.status_code == 422 and response.json()["code"] == "empty_note"


def test_other_account_note_404(api, db_session, portfolio):
    other = User(phone_number="+919000009119", created_at=NOW)
    db_session.add(other)
    db_session.flush()
    foreign = linked_note(db_session, portfolio, user_id=other.id, member_id=None, links=[])
    db_session.commit()
    path = f"/journal/notes/{foreign.id}"
    for response in (api.get(path), api.put(path, json={"expected_version": 1, "title": "Foreign"}),
                     api.delete(path), api.get(path+"/versions")):
        assert response.status_code == 404


def test_worth_noting_shape(api, db_session, portfolio):
    row = event(db_session, portfolio)
    db_session.commit()
    body = api.get("/journal/worth-noting").json()
    assert body["total"] == 1 and len(body["items"]) == 1
    assert set(body["items"][0]) == {"event_id", "kind", "label", "text", "source_label", "occurred_on"}
    assert body["items"][0]["event_id"] == str(row.id)
    draft = api.post(f"/journal/events/{row.id}/draft").json()
    assert draft["title"] == "Overlap rising: Alpha Flexi Cap and Beacon Large Cap"
    assert list(db_session.scalars(select(JournalNote))) == []
    assert api.post(f"/journal/events/{row.id}/dismiss").status_code == 204
    assert api.get("/journal/worth-noting").json()["total"] == 0


def test_attachment_no_store_header(api, db_session, portfolio, storage):
    saved = api.post("/journal/notes", json=payload(portfolio)).json()
    path = f"/journal/notes/{saved['id']}/attachments"
    response = api.post(path, files={"file": ("letter.pdf", PDF, "application/pdf")})
    assert response.status_code == 201 and response.headers["cache-control"] == "no-store"
    object_id = response.json()["stored_object_id"]
    download = api.get(path+f"/{object_id}")
    assert download.status_code == 200 and download.content == PDF
    assert download.headers["cache-control"] == "no-store"
    assert download.headers["content-type"] == "application/pdf"
    assert api.delete(path+f"/{object_id}").status_code == 204
    missing = api.get(path+f"/{object_id}")
    assert missing.status_code == 404 and missing.headers["cache-control"] == "no-store"


def test_note_list_includes_fund_links(api, portfolio):
    api.post('/journal/notes', json=payload(portfolio))
    response = api.get('/journal/notes')
    assert response.status_code == 200
    assert response.json()[0]['links'] == [
        {'kind': 'scheme', 'target_id': str(portfolio.scheme_id), 'label': 'Alpha Flexi Cap'}]


def test_journal_pdf_download_has_attachment_disposition(api, portfolio, storage):
    saved = api.post('/journal/notes', json=payload(portfolio)).json()
    path = f"/journal/notes/{saved['id']}/attachments"
    uploaded = api.post(path, files={'file': ('Review café.pdf', PDF, 'application/pdf')}).json()
    response = api.get(path + '/' + uploaded['stored_object_id'])
    assert response.status_code == 200 and response.content == PDF
    assert response.headers['content-disposition'] == "attachment; filename*=UTF-8''Review%20caf%C3%A9.pdf"
    assert response.headers['content-type'] == 'application/pdf'
    assert response.headers['cache-control'] == 'no-store'
    assert response.headers['x-content-type-options'] == 'nosniff'


def test_fund_notes_route(api, portfolio):
    saved = api.post("/journal/notes", json=payload(portfolio)).json()
    rows = api.get(f"/funds/{portfolio.scheme_id}/notes").json()
    assert [r["id"] for r in rows] == [saved["id"]]
    back = api.get("/journal/backlinks", params={"kind": "scheme", "id": str(portfolio.scheme_id)}).json()
    assert back == rows


def test_note_versions_review_and_trash_routes(api, db_session, portfolio):
    from datetime import timedelta
    saved = api.post("/journal/notes", json=payload(portfolio)).json()
    note_id = uuid.UUID(saved["id"])
    update_note(db_session, user_id=portfolio.user_id, note_id=note_id, expected_version=1,
                changes=NoteChanges(title="Updated"), now=NOW+timedelta(seconds=121))
    db_session.commit()
    path = f"/journal/notes/{note_id}"
    assert api.get(path+"/versions").json()[0]["title"] == "Why Alpha"
    restored = api.post(path+"/versions/1/restore", json={"expected_version": 2})
    assert restored.status_code == 200 and restored.json()["version"] == 3
    assert api.post(path+"/pin", json={"pinned": True}).json()["pinned"] is True
    assert api.post(path+"/review/snooze", json={"months": 3}).json()["review_on"] == "2027-03-02"
    assert api.post(path+"/follow-up").json()["review_on"] is None
    assert api.delete(path).status_code == 204
    assert api.get("/journal/notes").json() == []
    assert api.get("/journal/notes?view=trash").json()[0]["id"] == str(note_id)
    assert api.post(path+"/restore").status_code == 200


def test_types_templates_and_collections(api, portfolio):
    assert len(api.get("/journal/types").json()["builtins"]) == 8
    created = api.post("/journal/types", json={"name": "Insurance", "colour": "pink", "headings": ["Review"]})
    assert created.status_code == 201
    type_id = created.json()["id"]
    assert api.get("/journal/templates/custom", params={"custom_type_id": type_id}).json()["content"][0]["content"][0]["text"] == "Review"
    assert api.put(f"/journal/types/{type_id}", json={"name": "Cover", "colour": "teal"}).json()["name"] == "Cover"
    saved = api.post("/journal/notes", json=payload(portfolio, type_key="custom", custom_type_id=type_id)).json()
    target = api.post("/journal/types", json={"name": "Meetings", "colour": "pink"}).json()["id"]
    assert api.post(f"/journal/types/{type_id}/merge", json={"target_id": target}).json() == {"moved": 1}
    assert api.post(f"/journal/types/{type_id}/archive").status_code == 200
    collection = api.post("/journal/collections", json={"name": "Rahul", "filter": {"member_id": str(portfolio.member_id)}})
    assert collection.status_code == 201
    collection_id = collection.json()["id"]
    assert api.get(f"/journal/collections/{collection_id}/notes").json()[0]["id"] == saved["id"]
    assert len(api.get("/journal/collections").json()) == 1
    assert api.post("/journal/collections/reorder", json={"collection_ids": [collection_id]}).status_code == 204
    assert api.delete(f"/journal/collections/{collection_id}").status_code == 204


def test_blocks_context_and_timeline(api, portfolio):
    saved = api.post("/journal/notes", json=payload(portfolio)).json()
    block = api.post("/journal/fund-blocks", json={"scheme_id": str(portfolio.scheme_id)}).json()
    assert block["nav"] == "610.2700"
    assert api.post("/journal/fund-blocks/today", json={"block": block}).json()["nav_change_pct"] == "0.0"
    ctx = api.get("/journal/context", params={"scheme_id": str(portfolio.scheme_id)}).json()
    assert ctx["xirr"] == "19.1" and ctx["notes"][0]["id"] == saved["id"]
    rows = api.get("/journal/timeline").json()
    assert rows[0]["kind"] == "note" and rows[0]["note"]["id"] == saved["id"]
