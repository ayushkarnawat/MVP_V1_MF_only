from datetime import datetime, timedelta, timezone
from io import BytesIO
from unittest.mock import Mock

import pytest
from pypdf import PdfWriter

from app.api import vault as routes
from app.models.stored_objects import StoredObject
from app.models.vault import StatementInbox, VaultDocument
from app.services.stored_objects import store
from app.services.vault import documents, inbound_worker as worker
from app.services.vault.matching import Match
from tests.api.test_vault_documents_routes import vault, consent, FIXTURES
from tests.services.vault.test_inbox import inbound
from tests.services.vault.test_inbound_worker import mail

# Relative to the real clock: a fixed date made these fail once the real date passed it (the consent the test
# records is stamped with the real time, and the faked clock then looked earlier than that consent).
NOW = datetime.now(timezone.utc).replace(microsecond=0)


@pytest.fixture
def forwarded(vault, db_session, inbound, monkeypatch):
    consent(vault)
    box = StatementInbox(user_id=vault[1][0].id, token="abcdefgh12")
    db_session.add(box)
    db_session.commit()
    monkeypatch.setattr(worker, "accept", lambda *a: (box, []))
    monkeypatch.setattr(worker.matching, "match_owner", lambda *a, **kw: Match(None, None, None, "none"))
    monkeypatch.setattr(worker, "notify", Mock())
    monkeypatch.setattr(routes, "_forwarding", lambda *a: None)
    def send(data=None):
        item = worker.process(db_session, inbound, mail(data or (FIXTURES / "invented_soa.pdf").read_bytes()), NOW)[0]
        db_session.commit()
        return item
    return send


def at(monkeypatch, now):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now if tz else now.replace(tzinfo=None)
    monkeypatch.setattr(routes, "datetime", Clock)


def test_unmatched_forward_is_only_held_not_listed_or_counted_as_filed(vault, db_session, forwarded):
    item = forwarded()
    assert item.outcome == "needs_owner" and item.document_id is None
    assert item.held_object_id and item.held_until.replace(tzinfo=timezone.utc) == NOW + timedelta(hours=24)
    assert item.name_enc and "Invented Investor" not in item.name_enc
    assert db_session.query(VaultDocument).count() == 0
    assert vault[0]("GET", "/documents").json() == []
    assert vault[0]("GET", "/by-folio").json()["counts"]["have"] == 0


def test_unassigned_statement_is_shredded_at_24h(db_session, forwarded, tmp_path):
    item = forwarded()
    object_id = item.held_object_id
    assert worker.purge_held(db_session, NOW + timedelta(hours=24) - timedelta(seconds=1)) == 0
    assert worker.purge_held(db_session, NOW + timedelta(hours=24)) == 1
    db_session.commit()
    assert item.held_object_id is None and item.name_enc is None and item.document_id is None
    obj = db_session.get(StoredObject, object_id)
    assert obj.deleted_at and obj.storage_ref is None and obj.wrapped_key is None
    assert not [p for p in tmp_path.rglob("*") if p.is_file()]
    assert db_session.query(VaultDocument).count() == 0


def test_assignment_before_deadline_files_and_releases_hold(vault, db_session, forwarded, monkeypatch):
    item = forwarded()
    old_id = item.held_object_id
    at(monkeypatch, NOW + timedelta(hours=23))
    response = vault[0]("POST", f"/inbox/items/{item.id}/assign", json={
        "member_id": str(vault[2][0].id), "folio_id": str(vault[3][0].id)})
    assert response.status_code == 200, response.text
    doc = db_session.query(VaultDocument).one()
    assert doc.member_id == vault[2][0].id and doc.status == "filed" and doc.source == "forward"
    assert item.document_id == doc.id and item.outcome == "filed" and item.name_enc is None
    assert item.held_object_id is None
    assert store.read(db_session, doc.stored_object_id, user_id=vault[1][0].id) == (FIXTURES / "invented_soa.pdf").read_bytes()
    assert db_session.get(StoredObject, old_id).deleted_at
    assert worker.purge_held(db_session, NOW + timedelta(days=2)) == 0
    assert len(vault[0]("GET", "/documents").json()) == 1


@pytest.mark.parametrize("purged", [False, True])
def test_assignment_at_deadline_refused_even_before_hourly_purge(vault, db_session, forwarded, monkeypatch, purged):
    item = forwarded()
    if purged:
        worker.purge_held(db_session, NOW + timedelta(hours=24))
        db_session.commit()
    at(monkeypatch, NOW + timedelta(hours=24))
    response = vault[0]("POST", f"/inbox/items/{item.id}/assign", json={"member_id": str(vault[2][0].id)})
    assert response.status_code == 410 and response.json()["detail"]["code"] == "expired"
    assert db_session.query(VaultDocument).count() == 0


def test_assignment_requires_same_account_and_family(vault, db_session, forwarded, monkeypatch):
    item = forwarded()
    at(monkeypatch, NOW + timedelta(hours=1))
    response = vault[0]("POST", f"/inbox/items/{item.id}/assign", json={"member_id": str(vault[2][1].id)})
    assert response.status_code == 422
    vault[4][0] = vault[1][1]
    consent(vault)
    response = vault[0]("POST", f"/inbox/items/{item.id}/assign", json={"member_id": str(vault[2][1].id)})
    assert response.status_code == 404
    assert db_session.query(VaultDocument).count() == 0
    assert item.held_object_id


def test_dismiss_shreds_unassigned_statement(vault, db_session, forwarded):
    item = forwarded()
    old_id = item.held_object_id
    assert vault[0]("POST", f"/inbox/items/{item.id}/dismiss").status_code == 204
    assert item.held_object_id is None and item.name_enc is None
    assert db_session.get(StoredObject, old_id).deleted_at
    assert db_session.query(VaultDocument).count() == 0


def test_unlocking_unmatched_statement_preserves_original_deadline(db_session, forwarded, vault):
    writer = PdfWriter(clone_from=BytesIO((FIXTURES / "invented_soa.pdf").read_bytes()))
    writer.encrypt("invented-password")
    output = BytesIO()
    writer.write(output)
    item = forwarded(output.getvalue())
    assert item.outcome == "needs_password"
    old_id = item.held_object_id
    worker.unlock_item(db_session, user_id=vault[1][0].id, item_id=item.id,
        password="invented-password", now=NOW + timedelta(hours=23))
    db_session.commit()
    assert item.outcome == "needs_owner" and item.document_id is None
    assert item.held_object_id and item.held_object_id != old_id
    assert item.held_until.replace(tzinfo=timezone.utc) == NOW + timedelta(hours=24)
    assert db_session.get(StoredObject, old_id).deleted_at
    assert db_session.query(VaultDocument).count() == 0
