import base64
import json
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr

import boto3
from sqlalchemy import select

from app.config import settings
from app.models.vault import StatementInbox, StatementInboxItem, StatementPassword
from app.services.notifications.service import notify
from app.services.settings import get_setting
from app.services.stored_objects import envelope, store
from app.services.vault import documents, matching, passwords, reading, requests
from app.services.vault.inbox import Inbound, accept, configured_domain, sender_domain
from app.services.vault.storage import MB, VaultFull

logger = logging.getLogger(__name__)

parse_mail = BytesParser(policy=policy.default).parsebytes


def configured_bucket():
    bucket = getattr(settings, "vault_inbound_bucket", "")
    if not bucket:
        raise ValueError("Vault inbound bucket is not configured")
    return bucket


def _clean(value, maximum=200):
    return re.sub(r"[A-Z]{5}[0-9]{4}[A-Z]", "[removed]", str(value), flags=re.I)[:maximum]


def _cap_rejections(db, box):
    # Keep a bounded recent Why? history; a spoof flood must not grow account data forever.
    stale = db.scalars(select(StatementInboxItem).where(
        StatementInboxItem.user_id == box.user_id, StatementInboxItem.outcome == "rejected",
        StatementInboxItem.document_id.is_(None), StatementInboxItem.held_object_id.is_(None),
    ).order_by(StatementInboxItem.received_at.desc(), StatementInboxItem.id.desc()).offset(
        get_setting(db, "vault.inbox_per_hour", 30))).all()
    for item in stale:
        db.delete(item)
    db.flush()


def _rejection(db, box, inbound, now, reasons):
    domain = sender_domain(inbound.from_header)
    item = StatementInboxItem(inbox_id=box.id, user_id=box.user_id, received_at=now,
        sender_domain=_clean(domain), sender_masked=_clean("***@" + domain), subject=_clean(inbound.subject),
        outcome="rejected", reasons=reasons)
    db.add(item)
    db.flush()
    _cap_rejections(db, box)
    return item


def _secret(value, item):
    return base64.b64encode(envelope.encrypt_small(value.encode(), aad=f"vault-name:{item.user_id}:{item.id}".encode())).decode()


def _attention(db, box, item, kind="import_needs_you"):
    if box.notify_attention or kind == "cas_forwarded":
        notify(db, account_id=box.user_id, kind=kind, facts={}, dedupe_key=f"{kind}:{item.id}", now=item.received_at)


def _hold(db, item, data, mime, now):
    # No VaultDocument is created for a CAS or a file awaiting classification.
    obj = store.put(db, owner_user_id=item.user_id, data=data, name="forwarded.pdf" if mime == "application/pdf" else "forwarded.png",
        mime=mime, kind="vault_document")
    item.held_object_id = obj.id
    item.held_until = now + timedelta(hours=min(24, get_setting(db, "vault.held_cas_hours", 24)))


def _file(db, box, item, data, mime, result, now):
    if result.doc_class == "cas":
        item.outcome = "cas_not_kept"
        _hold(db, item, data, mime, now)
        _attention(db, box, item, "cas_forwarded")
        return
    match = matching.match_owner(db, user_id=box.user_id, reading=result)
    if match.member_id is None:
        if result.investor_name:
            item.name_enc = _secret(result.investor_name, item)
    try:
        doc = documents.file_document(db, user_id=box.user_id, data=data, name="statement.pdf" if mime == "application/pdf" else "statement.png",
            mime=mime, kind=result.doc_class if result.doc_class in ("soa", "gains", "confirmation") else "other",
            source="forward", member_id=match.member_id, title="Forwarded statement", issuer=result.issuer,
            folio_id=match.folio_id, scheme_id=match.scheme_id, period_from=result.period_from,
            period_to=result.period_to, pages=result.pages, inbox_item_id=item.id,
            status="filed" if match.member_id else "needs_owner")
        item.outcome, item.document_id = "filed" if match.member_id else "needs_owner", doc.id
        if match.member_id is None:
            _attention(db, box, item)
        requests.close_on_match(db, doc, now)
    except documents.DuplicateDocument as exc:
        item.outcome, item.document_id = "filed", exc.existing_id
    except VaultFull:
        item.outcome, item.reasons = "storage_full", ["storage_full"]
        _attention(db, box, item)


def _read_with_saved_password(db, box, data, mime, domain):
    result = reading.read_document(data, mime)
    if not result.locked:
        return data, result
    rows = db.scalars(select(StatementPassword).where(StatementPassword.user_id == box.user_id,
        StatementPassword.sender_domain == domain)).all()
    for row in rows:
        password = passwords.try_remembered(db, member_id=row.member_id, registrar=row.registrar)
        if password:
            try:
                plain = reading.unlock(data, password)
                result = reading.read_document(plain, mime)
                return plain, result
            except reading.WrongPassword:
                continue
    return data, result


def process(db, inbound, raw, now):
    box, reasons = accept(db, inbound, now)
    if box is None:
        if reasons and reasons[0] in ("sender_not_allowed", "not_signed", "virus"):
            token = re.fullmatch(r"statements\+([a-z0-9]{10})@" + re.escape(configured_domain()), inbound.recipient)
            known = db.scalar(select(StatementInbox).where(StatementInbox.token == token[1], StatementInbox.status == "active")) if token else None
            if known:
                return [_rejection(db, known, inbound, now, reasons)]
        return []
    message = parse_mail(raw)
    # Receipt verdicts apply to the original sender, never a header supplied by a forwarder.
    if parseaddr(str(message.get("From", "")))[1].lower() != parseaddr(inbound.from_header)[1].lower():
        return [_rejection(db, box, inbound, now, ["header_mismatch"])]
    domain = sender_domain(inbound.from_header)
    local = parseaddr(inbound.from_header)[1].split("@", 1)[0]
    base = dict(inbox_id=box.id, user_id=box.user_id, received_at=now, sender_domain=domain,
        sender_masked=_clean(local[:1] + "***@" + domain), subject=_clean(message.get("Subject", "")))
    if parseaddr(inbound.from_header)[1].lower() == "forwarding-noreply@google.com":
        body = message.get_body(preferencelist=("plain",))
        code = re.search(r"(?:confirmation code|verification code)\s*[:：]?\s*(\d{6,9})\b", body.get_content() if body else "", re.I)
        if not code:
            return [_rejection(db, box, inbound, now, ["invalid_forwarding_confirmation"])]
        box.gmail_code_enc = base64.b64encode(envelope.encrypt_small(code[1].encode(), aad=f"vault-gmail:{box.user_id}:{box.id}".encode())).decode()
        box.gmail_code_at = now
        item = StatementInboxItem(**base, outcome="gmail_code", reasons=[])
        db.add(item)
        db.flush()
        return [item]
    items = []
    for part in message.iter_attachments():
        item = StatementInboxItem(**base, id=uuid.uuid4(), attachment_name=_clean(part.get_filename() or "document.pdf"),
            outcome="rejected", reasons=[])
        db.add(item)
        db.flush()
        items.append(item)
        data, mime = part.get_payload(decode=True) or b"", part.get_content_type()
        maximum = get_setting(db, "vault.upload_max_mb", 10) * MB
        reason = reading.safety_check(data, part.get_filename() or "document.pdf", mime, max_bytes=maximum)
        if reason:
            item.reasons = [reason]
            continue
        data, result = _read_with_saved_password(db, box, data, mime, domain)
        if result.locked:
            item.outcome = "needs_password"
            _hold(db, item, data, mime, now)
            _attention(db, box, item)
            continue
        reason = reading.safety_check(data, "document.pdf" if mime == "application/pdf" else part.get_filename() or "document.png", mime, max_bytes=maximum)
        if reason:
            item.reasons = [reason]
            continue
        _file(db, box, item, data, mime, result, now)
    db.flush()
    _cap_rejections(db, box)
    return items or [_rejection(db, box, inbound, now, ["no_attachment"])]


def purge_held(db, now):
    rows = db.scalars(select(StatementInboxItem).where(StatementInboxItem.held_object_id.is_not(None),
        StatementInboxItem.held_until <= now).with_for_update()).all()
    for item in rows:
        store.delete(db, item.held_object_id, user_id=item.user_id)
        item.held_object_id, item.name_enc = None, None
    db.flush()
    return len(rows)


def unlock_item(db, *, user_id, item_id, password, remember=False, now):
    item = db.scalar(select(StatementInboxItem).where(StatementInboxItem.id == item_id,
        StatementInboxItem.user_id == user_id).with_for_update())
    if item is None:
        raise store.ObjectNotFound("Item not found")
    if not item.held_object_id or not item.held_until or requests.utc(item.held_until) <= requests.utc(now):
        raise TimeoutError("Held file expired")
    if item.outcome != "needs_password":
        raise ValueError("Item is not locked")
    data = store.read(db, item.held_object_id, user_id=user_id)
    plain = reading.unlock(data, password)
    result = reading.read_document(plain, "application/pdf")
    reason = reading.safety_check(plain, "document.pdf", "application/pdf", max_bytes=get_setting(db, "vault.upload_max_mb", 10) * MB)
    if reason:
        raise ValueError(reason)
    match = matching.match_owner(db, user_id=user_id, reading=result)
    if remember:
        registrar = requests.normalize(result.issuer)
        if not match.member_id or not registrar:
            raise ValueError("Password scope is not known")
        passwords.remember(db, user_id=user_id, member_id=match.member_id, registrar=registrar,
            sender_domain=item.sender_domain, password=password)
    old_id, deadline = item.held_object_id, item.held_until
    _file(db, db.get(StatementInbox, item.inbox_id), item, plain, "application/pdf", result, now)
    store.delete(db, old_id, user_id=user_id)
    if item.held_object_id == old_id:
        item.held_object_id = None
    elif item.held_object_id is not None:
        item.held_until = deadline
    db.flush()
    return item


def decode_event(event):
    if "Message" in event:
        event = json.loads(event["Message"])
    if "Records" in event:
        if len(event["Records"]) != 1:
            raise ValueError("Expected one SES receipt")
        event = event["Records"][0]["ses"]
    mail, receipt = event["mail"], event["receipt"]
    recipients = receipt["recipients"]
    if len(recipients) != 1:
        raise ValueError("Expected one recipient")
    action = receipt["action"]
    if action["type"] != "S3":
        raise ValueError("Expected stored mail")
    signatures = {m[1].lower().rstrip(".") for header in mail.get("headers", []) if header["name"].lower() == "dkim-signature"
        if (m := re.search(r"(?:^|;)\s*d\s*=\s*([^;\s]+)", header["value"], re.I))}
    # SES's aggregate verdict does not say which signature passed. Ambiguous signatures fail closed.
    domains = tuple(signatures) if len(signatures) == 1 and receipt.get("dkimVerdict", {}).get("status") == "PASS" else ()
    headers = mail["commonHeaders"]
    if len(headers.get("from", [])) != 1:
        raise ValueError("Expected one sender")
    return Inbound(recipients[0], headers["from"][0], headers.get("subject", ""), domains,
        receipt.get("spfVerdict", {}).get("status") == "PASS", receipt.get("virusVerdict", {}).get("status") == "PASS", action["objectKey"],
        dmarc_pass=receipt.get("dmarcVerdict", {}).get("status") == "PASS",
        headers_truncated=mail.get("headersTruncated", False))


def _receipt_event(event):
    if "Message" in event:
        event = json.loads(event["Message"])
    if "Records" in event:
        if len(event["Records"]) != 1:
            raise ValueError("Expected one SES receipt")
        event = event["Records"][0]["ses"]
    return event


def run_worker(db, *, queue_url, max_messages=10, sqs=None, s3=None):
    if not 1 <= max_messages <= 10:
        raise ValueError("max_messages must be between 1 and 10")
    bucket = configured_bucket()
    sqs, s3 = sqs or boto3.client("sqs"), s3 or boto3.client("s3")
    messages = sqs.receive_message(QueueUrl=queue_url, MaxNumberOfMessages=max_messages, WaitTimeSeconds=1).get("Messages", [])
    processed = 0
    for message in messages:
        key = None
        try:
            # Locate the trusted object before validating recipient/sender cardinality.
            event = json.loads(message["Body"])
            ses = _receipt_event(event)
            action = ses.get("receipt", {}).get("action", {})
            if action.get("bucketName", bucket) != bucket:
                raise ValueError("Unexpected inbound bucket")
            if action.get("type") == "S3":
                key = action.get("objectKey")
            inbound = decode_event(event)
            key = inbound.s3_key
        except (ValueError, KeyError, TypeError, IndexError, AttributeError):
            # Permanently malformed receipts never prevent the rest of a batch running.
            if not _acknowledge(sqs, s3, queue_url, message, bucket, key):
                continue
            processed += 1
            continue
        now = datetime.now(timezone.utc)
        try:
            with store.cleanup_on_failure():
                box, reasons = accept(db, inbound, now)
                if box is not None:
                    stream = s3.get_object(Bucket=bucket, Key=key)["Body"]
                    try:
                        raw = stream.read(get_setting(db, "vault.upload_max_mb", 10) * MB * 2 + 1)
                    finally:
                        stream.close()
                    if len(raw) > get_setting(db, "vault.upload_max_mb", 10) * MB * 2:
                        _rejection(db, box, inbound, now, ["too_large"])
                    else:
                        process(db, inbound, raw, now)
                elif reasons and reasons[0] in ("sender_not_allowed", "not_signed", "virus"):
                    process(db, inbound, b"", now)
                db.commit()
        except Exception:
            db.rollback()
            # Infrastructure and unexpected failures are retried through SQS visibility.
            # Do not log exception text: it may contain mail or document data.
            logger.warning("Vault inbound attempt failed; retaining mail for retry")
            continue
        if _acknowledge(sqs, s3, queue_url, message, bucket, key):
            processed += 1
    return processed


def _acknowledge(sqs, s3, queue_url, message, bucket, key):
    try:
        if key:
            s3.delete_object(Bucket=bucket, Key=key)
        sqs.delete_message(QueueUrl=queue_url, ReceiptHandle=message["ReceiptHandle"])
    except Exception:
        logger.warning("Vault inbound cleanup failed; retaining queue message for retry")
        return False
    return True
