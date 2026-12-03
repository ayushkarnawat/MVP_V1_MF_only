import json
from dataclasses import replace
from io import BytesIO
from unittest.mock import Mock

import pytest
from pypdf import PdfWriter

from app.models.stored_objects import StoredObject
from app.models.vault import StatementInbox, StatementInboxItem, VaultDocument
from app.services.stored_objects import store
from app.services.vault import inbound_worker as worker, inbox, documents, reading
from tests.services.vault.test_vault_documents import family, file
from tests.services.vault.test_inbox import NOW, inbound
from tests.services.vault.test_inbound_worker import mail
from tests.services.vault.test_reading import FIXTURES


def event(key="mail/1"):
    return {"mail": {"headersTruncated": False, "commonHeaders": {"from": ["service@camsonline.com"]},
        "headers": [{"name": "DKIM-Signature", "value": "v=1; d=camsonline.com; s=test"}]},
        "receipt": {"recipients": ["statements+abcdefgh12@vault.example.test"],
            "dkimVerdict": {"status": "PASS"}, "dmarcVerdict": {"status": "PASS"},
            "virusVerdict": {"status": "PASS"},
            "action": {"type": "S3", "bucketName": "invented", "objectKey": key}}}


def queue(*events):
    sqs, s3 = Mock(), Mock()
    sqs.receive_message.return_value = {"Messages": [
        {"Body": json.dumps(e), "ReceiptHandle": str(i)} for i, e in enumerate(events)]}
    return sqs, s3


@pytest.mark.parametrize("malformed", ["recipients", "from", "bucket", "json"])
def test_finding_1_bad_receipt_does_not_stall_batch(monkeypatch, malformed):
    bad, good = event("mail/bad"), event("mail/good")
    if malformed == "recipients":
        bad["receipt"]["recipients"].append("other@example.test")
    elif malformed == "from":
        bad["mail"]["commonHeaders"]["from"].append("other@example.test")
    elif malformed == "bucket":
        bad["receipt"]["action"]["bucketName"] = "untrusted"
    sqs, s3 = queue(bad, good)
    if malformed == "json":
        sqs.receive_message.return_value["Messages"][0]["Body"] = "{bad json"
    monkeypatch.setattr(worker, "configured_bucket", lambda: "invented")
    monkeypatch.setattr(worker, "accept", lambda *a: (None, ["unknown_token"]))
    assert worker.run_worker(Mock(), queue_url="q", sqs=sqs, s3=s3) == 2
    assert sqs.delete_message.call_count == 2
    deleted = [c.kwargs for c in s3.delete_object.call_args_list]
    assert {"Bucket": "invented", "Key": "mail/good"} in deleted
    if malformed in ("recipients", "from"):
        assert {"Bucket": "invented", "Key": "mail/bad"} in deleted
    assert all(c["Bucket"] == "invented" for c in deleted)
    s3.get_object.assert_not_called()


def enable(monkeypatch):
    monkeypatch.setattr(inbox, "configured_domain", lambda: "vault.example.test")
    monkeypatch.setattr(worker, "configured_domain", lambda: "vault.example.test")
    monkeypatch.setattr(inbox, "flag_enabled", lambda *a, **kw: True)
    monkeypatch.setattr(inbox, "has_consent", lambda *a: True)
    monkeypatch.setattr(inbox, "get_setting", lambda db, key, default: default)


def test_finding_2_spoof_flood_does_not_exhaust_accepted_limit(db_session, family, inbound, monkeypatch):
    enable(monkeypatch)
    box = StatementInbox(user_id=family[0][0].id, token="abcdefgh12")
    db_session.add(box)
    db_session.flush()
    for _ in range(31):
        worker.process(db_session, replace(inbound, dkim_pass_domains=()), b"", NOW)
    assert inbox.accept(db_session, inbound, NOW) == (box, [])


def test_finding_2_rejection_history_is_bounded(db_session, family, inbound, monkeypatch):
    enable(monkeypatch)
    box = StatementInbox(user_id=family[0][0].id, token="abcdefgh12")
    db_session.add(box)
    db_session.flush()
    for _ in range(35):
        worker.process(db_session, replace(inbound, dkim_pass_domains=()), b"", NOW)
    assert db_session.query(StatementInboxItem).count() <= 30


@pytest.mark.parametrize("failure", ["read", "process", "commit"])
def test_finding_3_transient_failure_retains_mail_and_continues(monkeypatch, failure):
    sqs, s3 = queue(event("mail/retry"), event("mail/good"))
    db = Mock()
    box = Mock()
    monkeypatch.setattr(worker, "configured_bucket", lambda: "invented")
    monkeypatch.setattr(worker, "get_setting", lambda db, key, default: default)
    monkeypatch.setattr(worker, "accept", Mock(side_effect=[(box, []), (None, ["unknown_token"])]))
    s3.get_object.return_value = {"Body": BytesIO(b"raw")}
    if failure == "read":
        s3.get_object.side_effect = OSError("temporary storage failure")
    elif failure == "process":
        monkeypatch.setattr(worker, "process", Mock(side_effect=RuntimeError("temporary failure")))
    else:
        monkeypatch.setattr(worker, "process", Mock())
        db.commit.side_effect = [RuntimeError("temporary database failure"), None]
    assert worker.run_worker(db, queue_url="q", sqs=sqs, s3=s3) == 1
    s3.delete_object.assert_called_once_with(Bucket="invented", Key="mail/good")
    sqs.delete_message.assert_called_once_with(QueueUrl="q", ReceiptHandle="1")
    db.rollback.assert_called_once()


@pytest.mark.parametrize("failure", ["process", "commit"])
def test_finding_3_rollback_removes_every_written_blob(db_session, family, monkeypatch, tmp_path, failure):
    user = family[0][0]
    box = StatementInbox(user_id=user.id, token="abcdefgh12")
    db_session.add(box)
    db_session.commit()
    sqs, s3 = queue(event())
    s3.get_object.return_value = {"Body": BytesIO(b"raw")}
    monkeypatch.setattr(worker, "configured_bucket", lambda: "invented")
    monkeypatch.setattr(worker, "accept", lambda *a: (box, []))
    monkeypatch.setattr(worker, "get_setting", lambda db, key, default: default)
    def fail(*args):
        for i in range(2):
            store.put(db_session, owner_user_id=user.id, data=b"invented", name=f"{i}.pdf",
                      mime="application/pdf", kind="vault_document")
        if failure == "process":
            raise RuntimeError("failure after storing attachments")
    monkeypatch.setattr(worker, "process", fail)
    if failure == "commit":
        monkeypatch.setattr(db_session, "commit", Mock(side_effect=RuntimeError("failed commit")))
    assert worker.run_worker(db_session, queue_url="q", sqs=sqs, s3=s3) == 0
    assert db_session.query(StoredObject).count() == 0
    assert not list(tmp_path.rglob("*.enc"))
    assert not [p for p in tmp_path.rglob("*") if p.is_file()]
    s3.delete_object.assert_not_called()
    sqs.delete_message.assert_not_called()


@pytest.mark.parametrize("verdict", ["FAIL", "GRAY", "PROCESSING_FAILED", None])
def test_finding_4_requires_dmarc_pass(verdict, monkeypatch, inbound):
    enable(monkeypatch)
    e = event()
    e["receipt"]["dmarcVerdict"] = {"status": verdict}
    db = Mock()
    db.scalar.side_effect = [Mock(status="active"), 0]
    assert inbox.accept(db, worker.decode_event(e), NOW)[1] == ["not_signed"]


def test_finding_4_truncated_headers_rejected(monkeypatch):
    enable(monkeypatch)
    e = event()
    e["mail"]["headersTruncated"] = True
    db = Mock()
    db.scalar.side_effect = [Mock(status="active"), 0]
    assert inbox.accept(db, worker.decode_event(e), NOW)[1] == ["not_signed"]


def test_finding_6_owner_password_only_pdf_can_be_read_and_filed(db_session, family):
    writer = PdfWriter(clone_from=BytesIO((FIXTURES / "invented_soa.pdf").read_bytes()))
    writer.encrypt(user_password="", owner_password="invented-owner")
    output = BytesIO()
    writer.write(output)
    data = output.getvalue()
    result = reading.read_document(data, "application/pdf")
    assert not result.locked and result.doc_class == "soa"
    doc = documents.file_document(db_session, user_id=family[0][0].id, member_id=family[1][0].id,
        data=data, name="statement.pdf", mime="application/pdf", kind="soa", source="upload", title="Statement")
    assert doc.status == "filed"


def test_minor_member_removal_shreds_documents_including_shared_reports(db_session, family):
    from app.services.import_.deletion import delete_member_portfolio
    user, member = family[0][0], family[1][0]
    sole = file(db_session, user, member)
    shared = file(db_session, user, data=b"shared report")
    from app.models.user import HouseholdMember
    other = HouseholdMember(user_id=user.id, name="Invented sibling", created_at=NOW)
    db_session.add(other)
    db_session.flush()
    shared.member_ids = [str(member.id), str(other.id)]
    unaffected = file(db_session, family[0][1], family[1][1], data=b"other family")
    ids = [sole.id, shared.id]
    objects = [sole.stored_object_id, shared.stored_object_id]
    db_session.commit()
    delete_member_portfolio(db_session, user.id, member.id, remove_member=True)
    db_session.expire_all()
    for id_ in ids:
        doc = db_session.get(VaultDocument, id_)
        assert doc is None or (doc.deleted_at and not doc.member_ids and doc.member_id is None)
    for id_ in objects:
        obj = db_session.get(StoredObject, id_)
        assert obj.deleted_at and obj.wrapped_key is None and obj.storage_ref is None
    assert db_session.get(VaultDocument, unaffected.id).deleted_at is None


def test_finding_3_content_rejection_is_committed_and_acknowledged(db_session, family, monkeypatch):
    box = StatementInbox(user_id=family[0][0].id, token="abcdefgh12")
    db_session.add(box)
    db_session.commit()
    sqs, s3 = queue(event())
    s3.get_object.return_value = {"Body": BytesIO(mail(b"invalid PDF"))}
    monkeypatch.setattr(worker, "configured_bucket", lambda: "invented")
    monkeypatch.setattr(worker, "accept", lambda *a: (box, []))
    assert worker.run_worker(db_session, queue_url="q", sqs=sqs, s3=s3) == 1
    item = db_session.query(StatementInboxItem).one()
    assert item.outcome == "rejected" and item.reasons == ["not_pdf_or_image"]
    assert db_session.query(StoredObject).count() == 0
    s3.delete_object.assert_called_once()
    sqs.delete_message.assert_called_once()


def test_finding_3_successful_file_survives_cleanup_scope(db_session, family, monkeypatch):
    box = StatementInbox(user_id=family[0][0].id, token="abcdefgh12")
    db_session.add(box)
    db_session.commit()
    sqs, s3 = queue(event())
    data = (FIXTURES / "invented_soa.pdf").read_bytes()
    s3.get_object.return_value = {"Body": BytesIO(mail(data))}
    monkeypatch.setattr(worker, "configured_bucket", lambda: "invented")
    monkeypatch.setattr(worker, "accept", lambda *a: (box, []))
    monkeypatch.setattr(worker, "notify", Mock())
    assert worker.run_worker(db_session, queue_url="q", sqs=sqs, s3=s3) == 1
    item = db_session.query(StatementInboxItem).one()
    assert item.outcome == "needs_owner" and item.document_id is None
    assert store.read(db_session, item.held_object_id, user_id=box.user_id) == data
