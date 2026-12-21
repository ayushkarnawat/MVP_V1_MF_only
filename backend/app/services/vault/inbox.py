import re
import secrets
import string
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parseaddr

from sqlalchemy import func, select

from app.config import settings
from app.models.enums import ConsentAction, ConsentPurpose
from app.models.user import User
from app.models.vault import StatementInbox, StatementInboxItem
from app.services.admin import content
from app.services.legal.consent import latest_state
from app.services.settings import flag_enabled, get_setting


@dataclass(frozen=True)
class Inbound:
    recipient: str
    from_header: str
    subject: str
    dkim_pass_domains: tuple[str, ...]
    spf_pass: bool
    virus_pass: bool
    s3_key: str
    dmarc_pass: bool = True
    headers_truncated: bool = False


def configured_domain():
    domain = getattr(settings, "vault_inbox_domain", "")
    if not domain:
        raise ValueError("Vault inbox domain is not configured")
    return domain.lower()


def inbox_address(inbox):
    return f"statements+{inbox.token}@{configured_domain()}"


def has_consent(db, user_id, key="vault_forwarding"):
    doc = content.current(db, "consent", key, on=datetime.now(timezone.utc).date())
    state = latest_state(db, user_id).get(ConsentPurpose(key))
    return bool(doc and state and state.action == ConsentAction.GIVEN and state.document_version == str(doc.version))


def ensure_inbox(db, *, user_id):
    # Serialize token creation/rotation for one account.
    db.scalar(select(User.id).where(User.id == user_id).with_for_update())
    row = db.scalar(select(StatementInbox).where(StatementInbox.user_id == user_id,
        StatementInbox.status != "revoked").order_by(StatementInbox.created_at.desc()).limit(1))
    if row is None:
        row = StatementInbox(user_id=user_id, token="".join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(10)))
        db.add(row)
        db.flush()
    return row


def rotate_inbox(db, *, user_id):
    row = ensure_inbox(db, user_id=user_id)
    row.status, row.revoked_at, row.gmail_code_enc, row.gmail_code_at = "revoked", datetime.now(timezone.utc), None, None
    db.flush()
    return ensure_inbox(db, user_id=user_id)


def set_inbox(db, *, user_id, accepting=None, notify_attention=None):
    row = ensure_inbox(db, user_id=user_id)
    if accepting is not None:
        row.status = "active" if accepting else "paused"
    if notify_attention is not None:
        row.notify_attention = notify_attention
    db.flush()
    return row


def sender_domain(from_header):
    return parseaddr(from_header)[1].rsplit("@", 1)[-1].lower().rstrip(".")


def accept(db, inbound, now):
    match = re.fullmatch(r"statements\+([a-z0-9]{10})@" + re.escape(configured_domain()), inbound.recipient)
    if not match:
        return None, ["unknown_token"]
    row = db.scalar(select(StatementInbox).where(StatementInbox.token == match[1]).with_for_update())
    if row is None:
        return None, ["unknown_token"]
    if row.status != "active":
        return None, ["revoked" if row.status == "revoked" else "paused"]
    if not flag_enabled(db, "vault_forwarding", account_id=row.user_id):
        return None, ["flag_off"]
    if not has_consent(db, row.user_id) or not has_consent(db, row.user_id, "vault_storing"):
        return None, ["consent_required"]
    domain = sender_domain(inbound.from_header)
    allow = get_setting(db, "vault.sender_allow_list", ["camsonline.com", "kfintech.com", "nsdl.co.in", "cdslindia.com"])
    gmail = parseaddr(inbound.from_header)[1].lower() == "forwarding-noreply@google.com"
    if not gmail and not any(domain == d or domain.endswith("." + d) for d in allow):
        return None, ["sender_not_allowed"]
    if inbound.headers_truncated or not inbound.dmarc_pass or domain not in {d.lower().rstrip(".") for d in inbound.dkim_pass_domains}:
        return None, ["not_signed"]
    if not inbound.virus_pass:
        return None, ["virus"]
    count = db.scalar(select(func.count()).select_from(StatementInboxItem).where(StatementInboxItem.user_id == row.user_id,
        StatementInboxItem.received_at > now - timedelta(hours=1), StatementInboxItem.outcome != "rejected"))
    if count >= get_setting(db, "vault.inbox_per_hour", 30):
        return None, ["rate_limited"]
    row.last_received_at = now
    return row, []
