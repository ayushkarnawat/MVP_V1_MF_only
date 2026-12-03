import uuid
from dataclasses import replace
from datetime import timedelta
from email.message import EmailMessage
from unittest.mock import Mock

from app.services.vault import inbound_worker as worker
from tests.services.vault.test_inbox import NOW, accepted, inbound
from tests.services.vault.test_documents import family
from tests.services.vault.test_requests import folios


def mail(data=b"invented", name="statement.pdf"):
    msg = EmailMessage()
    msg["From"] = "service@camsonline.com"
    msg["To"] = "statements+abcdefgh12@vault.example.test"
    msg["Subject"] = "Statement"
    msg.set_content("A document. Links are never followed.")
    msg.add_attachment(data, maintype="application", subtype="pdf", filename=name)
    return msg.as_bytes()


def test_rejected_mail_is_not_parsed(inbound, monkeypatch):
    monkeypatch.setattr(worker, "accept", lambda *a: (None, ["revoked"]))
    parse = Mock()
    monkeypatch.setattr(worker, "parse_mail", parse)
    assert worker.process(Mock(), inbound, b"not even mail", NOW) == []
    parse.assert_not_called()


def test_forwarded_cas_held_24h_then_shredded(db_session, family, inbound, monkeypatch):
    from app.models.vault import StatementInbox, VaultDocument
    from app.services.stored_objects import store
    from tests.services.vault.test_reading import REALISTIC
    user = family[0][0]
    box = StatementInbox(user_id=user.id, token="abcdefgh12")
    db_session.add(box)
    db_session.flush()
    monkeypatch.setattr(worker, "accept", lambda *a: (box, []))
    monkeypatch.setattr(worker, "notify", Mock())
    data = worker.reading.unlock(next(REALISTIC.glob("*.pdf")).read_bytes(), "MF@123")
    item = worker.process(db_session, inbound, mail(data), NOW)[0]
    assert item.outcome == "cas_not_kept" and item.held_until == NOW + timedelta(hours=24)
    assert db_session.query(VaultDocument).count() == 0
    assert worker.purge_held(db_session, NOW+timedelta(hours=24)) == 1
    assert item.held_object_id is None


def test_gmail_forward_dkim_pass_spf_fail_is_filed(db_session, folios, inbound, monkeypatch):
    from app.models.vault import StatementInbox, VaultDocument
    from tests.services.vault.test_reading import FIXTURES
    user, member, rows = folios
    box = StatementInbox(user_id=user.id, token="abcdefgh12")
    db_session.add(box)
    db_session.flush()
    monkeypatch.setattr(worker, "accept", lambda *a: (box, []))
    monkeypatch.setattr(worker, "notify", Mock())
    assert not inbound.spf_pass and inbound.dkim_pass_domains == ("camsonline.com",)
    item = worker.process(db_session, inbound, mail((FIXTURES / "invented_soa.pdf").read_bytes()), NOW)[0]
    doc = db_session.get(VaultDocument, item.document_id)
    assert item.outcome == "filed" and doc.source == "forward" and doc.member_id == member.id


def test_gmail_code_shown_never_filed(monkeypatch):
    from app.models.vault import StatementInbox
    box = StatementInbox(id=uuid.uuid4(), user_id=uuid.uuid4(), token="abcdefgh12")
    monkeypatch.setattr(worker, "accept", lambda *a: (box, []))
    msg = EmailMessage()
    msg["From"] = "forwarding-noreply@google.com"
    msg.set_content("Confirmation code: 482913")
    incoming = worker.Inbound("statements+abcdefgh12@vault.example.test", "forwarding-noreply@google.com", "Confirm", ("google.com",), False, True, "mail/1")
    file = Mock()
    monkeypatch.setattr(worker.documents, "file_document", file)
    rows = worker.process(Mock(), incoming, msg.as_bytes(), NOW)
    assert rows[0].outcome == "gmail_code"
    assert "482913" not in box.gmail_code_enc
    file.assert_not_called()


def test_locked_soa_uses_remembered_else_needs_password(inbound, monkeypatch):
    from app.models.vault import StatementInbox
    from tests.services.vault.test_reading import FIXTURES
    from io import BytesIO
    from pypdf import PdfWriter
    box = StatementInbox(id=uuid.uuid4(), user_id=uuid.uuid4(), token="abcdefgh12", notify_attention=True)
    monkeypatch.setattr(worker, "accept", lambda *a: (box, []))
    monkeypatch.setattr(worker, "notify", Mock())
    hold = Mock()
    monkeypatch.setattr(worker, "_hold", hold)
    writer = PdfWriter(clone_from=BytesIO((FIXTURES / "invented_soa.pdf").read_bytes()))
    writer.encrypt("invented")
    out = BytesIO()
    writer.write(out)
    db = Mock()
    db.scalars.return_value.all.return_value = []
    monkeypatch.setattr(worker, "get_setting", lambda db, key, default: default)
    rows = worker.process(db, inbound, mail(out.getvalue()), NOW)
    assert rows[0].outcome == "needs_password" and hold.call_count == 1
    db.scalars.return_value.all.return_value = [type("Saved", (), {"member_id": uuid.uuid4(), "registrar": "cams"})()]
    monkeypatch.setattr(worker.passwords, "try_remembered", lambda *a, **kw: "invented")
    file = Mock()
    monkeypatch.setattr(worker, "_file", file)
    worker.process(db, inbound, mail(out.getvalue()), NOW)
    assert file.call_args.args[5].doc_class == "soa"


def test_same_file_twice_one_document(inbound, monkeypatch):
    from app.models.vault import StatementInbox, StatementInboxItem
    from types import SimpleNamespace
    from tests.services.vault.test_reading import FIXTURES
    box = StatementInbox(id=uuid.uuid4(), user_id=uuid.uuid4(), token="abcdefgh12", notify_attention=True)
    item = StatementInboxItem(id=uuid.uuid4(), user_id=box.user_id)
    match = SimpleNamespace(member_id=uuid.uuid4(), folio_id=uuid.uuid4(), scheme_id=uuid.uuid4())
    monkeypatch.setattr(worker.matching, "match_owner", lambda *a, **k: match)
    existing = uuid.uuid4()
    monkeypatch.setattr(worker.documents, "file_document", Mock(side_effect=worker.documents.DuplicateDocument(existing)))
    data = (FIXTURES / "invented_soa.pdf").read_bytes()
    worker._file(Mock(), box, item, data, "application/pdf", worker.reading.read_document(data, "application/pdf"), NOW)
    assert item.outcome == "filed" and item.document_id == existing


def test_owner_assignment_route_registered():
    from app.api.vault import router
    assert any(r.path == "/vault/inbox/items/{item_id}/assign" and "POST" in r.methods for r in router.routes)


def test_unmatched_soa_kept_for_assignment_without_temporary_cas_hold(monkeypatch):
    from app.models.vault import StatementInbox, StatementInboxItem
    from app.services.vault.matching import Match
    from tests.services.vault.test_reading import FIXTURES
    from types import SimpleNamespace
    box = StatementInbox(id=uuid.uuid4(), user_id=uuid.uuid4(), token="abcdefgh12", notify_attention=True)
    item = StatementInboxItem(id=uuid.uuid4(), user_id=box.user_id, received_at=NOW)
    monkeypatch.setattr(worker.matching, "match_owner", lambda *a, **k: Match(None, None, None, "none"))
    file = Mock(return_value=SimpleNamespace(id=uuid.uuid4()))
    monkeypatch.setattr(worker.documents, "file_document", file)
    monkeypatch.setattr(worker, "notify", Mock())
    monkeypatch.setattr(worker.requests, "close_on_match", Mock())
    hold = Mock()
    monkeypatch.setattr(worker, "_hold", hold)
    data = (FIXTURES / "invented_soa.pdf").read_bytes()
    worker._file(Mock(), box, item, data, "application/pdf", worker.reading.read_document(data, "application/pdf"), NOW)
    assert item.outcome == "needs_owner" and item.document_id == file.return_value.id
    assert item.held_object_id is None
    assert file.call_args.kwargs["status"] == "needs_owner"
    hold.assert_not_called()


def test_forwarded_cas_deadline_without_database(monkeypatch):
    from app.models.vault import StatementInbox, StatementInboxItem
    from tests.services.vault.test_reading import REALISTIC
    box = StatementInbox(id=uuid.uuid4(), user_id=uuid.uuid4(), token="abcdefgh12")
    item = StatementInboxItem(id=uuid.uuid4(), user_id=box.user_id, received_at=NOW)
    db = Mock()
    object_id = uuid.uuid4()
    monkeypatch.setattr(worker.store, "put", Mock(return_value=type("Object", (), {"id": object_id})()))
    monkeypatch.setattr(worker, "get_setting", lambda db, key, default: default)
    monkeypatch.setattr(worker, "notify", Mock())
    data = worker.reading.unlock(next(REALISTIC.glob("*.pdf")).read_bytes(), "MF@123")
    worker._file(db, box, item, data, "application/pdf", worker.reading.read_document(data, "application/pdf"), NOW)
    assert item.outcome == "cas_not_kept" and item.held_until == NOW + timedelta(hours=24)
    db.scalars.return_value.all.return_value = [item]
    delete = Mock()
    monkeypatch.setattr(worker.store, "delete", delete)
    assert worker.purge_held(db, NOW + timedelta(hours=24)) == 1
    delete.assert_called_once_with(db, object_id, user_id=box.user_id)
    assert item.held_object_id is None


def test_ses_verdict_without_aligned_verified_signature_is_refused():
    event = {"mail": {"commonHeaders": {"from": ["x@camsonline.com"]}, "headers": [
        {"name": "DKIM-Signature", "value": "v=1; d=evil.test; s=test"}]}, "receipt": {
        "recipients": ["statements+abcdefgh12@vault.example.test"], "dkimVerdict": {"status": "PASS"},
        "spfVerdict": {"status": "FAIL"}, "virusVerdict": {"status": "PASS"},
        "action": {"type": "S3", "bucketName": "invented", "objectKey": "mail/1"}}}
    result = worker.decode_event(event)
    assert result.dkim_pass_domains == ("evil.test",)
    event["mail"]["headers"].append({"name": "DKIM-Signature", "value": "v=1; d=camsonline.com; s=forged"})
    assert worker.decode_event(event).dkim_pass_domains == ()


def test_raw_mail_deleted_even_when_processing_fails(monkeypatch):
    inbound = worker.Inbound("a", "b", "c", (), False, True, "mail/1")
    sqs, s3, db = Mock(), Mock(), Mock()
    sqs.receive_message.return_value = {"Messages": [{"Body": "{}", "ReceiptHandle": "invented"}]}
    monkeypatch.setattr(worker, "decode_event", lambda *a: inbound)
    monkeypatch.setattr(worker, "configured_bucket", lambda: "invented")
    monkeypatch.setattr(worker, "accept", lambda *a: (None, ["unknown_token"]))
    worker.run_worker(db, queue_url="invented", sqs=sqs, s3=s3)
    s3.get_object.assert_not_called()
    s3.delete_object.assert_called_once_with(Bucket="invented", Key="mail/1")
    sqs.delete_message.assert_called_once()


def test_processing_failure_retries_without_rejection_or_mail_deletion(monkeypatch):
    from types import SimpleNamespace
    incoming = worker.Inbound("a", "x@camsonline.com", "Statement", (), False, True, "mail/1")
    sqs, s3, db = Mock(), Mock(), Mock()
    sqs.receive_message.return_value = {"Messages": [{"Body": "{}", "ReceiptHandle": "invented"}]}
    box = SimpleNamespace(id=uuid.uuid4(), user_id=uuid.uuid4())
    monkeypatch.setattr(worker, "decode_event", lambda *a: incoming)
    monkeypatch.setattr(worker, "configured_bucket", lambda: "invented")
    monkeypatch.setattr(worker, "accept", lambda *a: (box, []))
    monkeypatch.setattr(worker, "get_setting", lambda db, key, default: default)
    s3.get_object.return_value = {"Body": Mock(read=lambda n: b"invented")}
    monkeypatch.setattr(worker, "process", Mock(side_effect=RuntimeError("invented internal error")))
    assert worker.run_worker(db, queue_url="invented", sqs=sqs, s3=s3) == 0
    db.rollback.assert_called_once()
    db.add.assert_not_called()
    sqs.delete_message.assert_not_called()
    s3.delete_object.assert_not_called()


def test_known_spoof_rejection_has_why_without_parsing(inbound, monkeypatch):
    from app.models.vault import StatementInbox
    box = StatementInbox(id=uuid.uuid4(), user_id=uuid.uuid4(), token="abcdefgh12", status="active")
    db = Mock()
    db.scalar.return_value = box
    db.scalars.return_value.all.return_value = []
    monkeypatch.setattr(worker, "get_setting", lambda db, key, default: default)
    monkeypatch.setattr(worker, "accept", lambda *a: (None, ["not_signed"]))
    monkeypatch.setattr(worker, "configured_domain", lambda: "vault.example.test")
    parse = Mock()
    monkeypatch.setattr(worker, "parse_mail", parse)
    rows = worker.process(db, inbound, b"unparsed", NOW)
    assert rows[0].outcome == "rejected" and rows[0].reasons == ["not_signed"]
    parse.assert_not_called()
