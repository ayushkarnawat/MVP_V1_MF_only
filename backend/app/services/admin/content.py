"""Versioned admin content. Callers own transactions."""
import hashlib
from datetime import date, datetime, timezone
from sqlalchemy import select, func
from app.models.admin_modules import ContentVersion
from app.models.admin import AdminUser
from app.services.admin.audit import audit, audit_system
from app.services.admin.roles import has_permission

def authorize(actor, permission="settings.draft"):
    if actor.status != "active" or not has_permission(actor.role, permission):
        raise PermissionError("permission_denied")

def current(db, kind, key, *, on: date):
    return db.scalar(select(ContentVersion).where(ContentVersion.kind == kind, ContentVersion.key == key,
        ContentVersion.status == "published", ContentVersion.effective_from <= on)
        .order_by(ContentVersion.effective_from.desc(), ContentVersion.version.desc()).limit(1))

def draft(db, actor, *, kind, key, body, effective_from, reason, needs_legal_ok=False):
    authorize(actor)
    if kind not in {"consent", "tutorial", "email_template", "registrar_steps", "mira_explainer"} or not key.strip():
        raise ValueError("Invalid content kind or key")
    if kind == "email_template":
        template(body)
        from app.services.notifications.templates import DEFAULT_TEMPLATES
        if key not in DEFAULT_TEMPLATES:
            raise ValueError("Unknown notification kind")
    return _insert(db, actor, created_by=actor.id, kind=kind, key=key, body=body,
        effective_from=effective_from, reason=reason, needs_legal_ok=needs_legal_ok)


def _insert(db, actor, *, created_by, kind, key, body, effective_from, reason, needs_legal_ok):
    version = (db.scalar(select(func.max(ContentVersion.version)).where(ContentVersion.kind == kind, ContentVersion.key == key)) or 0)+1
    row = ContentVersion(kind=kind, key=key, body=body, version=version, effective_from=effective_from,
        created_by=created_by, needs_legal_ok=needs_legal_ok or kind == "consent")
    if actor is None:
        audit_system(db, "content.draft", f"{kind}:{key}:{version}", reason=reason)
    else:
        audit(db, actor, "content.draft", f"{kind}:{key}:{version}", reason=reason)
    db.add(row)
    db.flush()
    return row

def _row(db, row_id):
    row = db.get(ContentVersion, row_id)
    if row is None:
        raise ValueError("Content not found")
    return row

def approve(db, actor, row_id, *, reason):
    authorize(actor, "settings.approve")
    row = _row(db, row_id)
    if row.status != "draft":
        raise ValueError("Only drafts can be approved")
    audit(db, actor, "content.approve", str(row.id), reason=reason)
    row.approved_by, row.status = actor.id, "approved"
    db.flush()
    return row

def publish(db, actor, row_id, *, reason):
    authorize(actor, "settings.approve")
    row = _row(db, row_id)
    if row.needs_legal_ok and row.approved_by is None:
        raise PermissionError("Legal approval required")
    if row.status not in {"draft", "approved"}:
        raise ValueError("Content is not publishable")
    if row.kind == "consent" and (row.key == "mira" or row.key.startswith("mira_")):
        text_hi = row.body.get("text_hi") if isinstance(row.body, dict) else None
        if not isinstance(text_hi, str) or not text_hi.strip():
            raise ValueError("Hindi text (text_hi) is required for Mira consent")
    if row.kind == "mira_explainer":
        from app.models.mira import MiraLibrarySection
        body = row.body if isinstance(row.body, dict) else {}
        for lang in ("en", "hi"):
            lang_body = body.get(lang)
            if (not isinstance(lang_body, dict)
                    or not isinstance(lang_body.get("heading"), str) or not lang_body["heading"].strip()
                    or not isinstance(lang_body.get("body"), str) or not lang_body["body"].strip()):
                raise ValueError(f"Heading and body for '{lang}' are required for mira_explainer")
        existing = set(db.scalars(select(MiraLibrarySection.language).where(
            MiraLibrarySection.content_version_id == row.id)))
        review_due = body.get("review_due_on")
        review_due_on = date.fromisoformat(review_due) if isinstance(review_due, str) and review_due else None
        for lang in ("en", "hi"):
            if lang not in existing:
                db.add(MiraLibrarySection(
                    content_version_id=row.id, topic_key=row.key, language=lang,
                    heading=body[lang]["heading"], body=body[lang]["body"], review_due_on=review_due_on,
                ))
    audit(db, actor, "content.publish", str(row.id), reason=reason)
    row.status, row.published_at = "published", datetime.now(timezone.utc)
    db.flush()
    return row

def template(body):
    from app.services.notifications.templates import EmailTemplate
    if not isinstance(body, dict) or any(not isinstance(body.get(k), str) or not body[k].strip() for k in ("subject", "headline", "link_path")):
        raise ValueError("Invalid email template")
    if not isinstance(body.get("lines"), list) or any(not isinstance(x, str) for x in body["lines"]):
        raise ValueError("Invalid template lines")
    return EmailTemplate(body["subject"], body["headline"], tuple(body["lines"]), body["link_path"])

def test_send(db, actor, row_id, *, provider=None):
    authorize(actor)
    row = _row(db, row_id)
    if row.kind != "email_template":
        raise ValueError("An email template is required")
    from html import escape
    if provider is None:
        from app.services.auth.email_provider import get_email_provider
        provider = get_email_provider()
    value = template(row.body)
    return provider.send_email(actor.email, value.subject, "\n\n".join((value.headline, *value.lines)),
        "<h1>"+escape(value.headline)+"</h1>"+"".join("<p>"+escape(x)+"</p>" for x in value.lines))

VAULT_CONSENT_TEXT = {
    "vault_storing": """**Keep documents in your Vault**

- Unifolio stores the mutual fund documents you upload or have sent to your Vault, so you can view and download them.
- These documents can contain personal details, including PAN, as printed on them.
- Files are stored encrypted. Unifolio support staff cannot open them.
- CAS files are not kept in the Vault.
- A file password is remembered only if you tick that option; it is stored encrypted.
- You can delete any document at any time. Deleting your account removes your documents and saved passwords.
- Removing a family member removes their documents. Copies in system backups expire with the backups.""",
    "vault_forwarding": """**Receive documents by email**

- Unifolio gives you a private forwarding address. Documents attached to emails sent there from recognised senders are filed in your Vault. If we cannot tell whose a document is, we hold it for up to 24 hours for you to choose, then remove it.
- Unifolio reads only what is sent to that address; it does not connect to your mailbox.
- Activity shows what arrived and what happened to it.
- A forwarded CAS is held for up to 24 hours so you can import it, then removed. The clean-up can take about an hour longer.
- You can turn forwarding off at any time.""",
}

_LEGACY_VAULT_CONSENT_SHA256 = {
    "vault_storing": "835b8ab8202b61784840bb13eaf99a1c9e9e8773362468e169625df91d6c76de",
    "vault_forwarding": "3844261fe0716ecd2bf2af9bb2a0f323e0d22a12cc080b2513ab99b50073b4ac",
}


def seed_consents(db, actor, *, created_by=None):
    """Create missing consent drafts; never approve, publish or rewrite a row.

    `actor=None` is the start-up path: there is no signed-in admin, so the audit
    entry is written as the system actor and `created_by` (a NOT NULL column) must be
    given. Only keys with real wording are seeded: the old empty-text
    `mfcentral_fetch` placeholder could be approved and published by mistake, so it
    is no longer created here. Returns the created rows.
    """
    if actor is not None:
        authorize(actor)
        created_by = actor.id
    elif created_by is None:
        raise ValueError("A creator is required for system seeding")
    created = []
    for key, text in VAULT_CONSENT_TEXT.items():
        if not text.strip():
            continue
        latest = db.scalar(select(ContentVersion).where(ContentVersion.kind == "consent", ContentVersion.key == key)
            .order_by(ContentVersion.version.desc()).limit(1))
        if latest is None:
            created.append(_insert(db, actor, created_by=created_by, kind="consent", key=key, body={"text": text},
                effective_from=date.today(), needs_legal_ok=True, reason="Seed consent for legal review"))
        elif isinstance(latest.body, dict) and set(latest.body) == {"text"}:
            old = latest.body["text"]
            if isinstance(old, str) and hashlib.sha256(old.encode()).hexdigest() == _LEGACY_VAULT_CONSENT_SHA256[key]:
                created.append(_insert(db, actor, created_by=created_by, kind="consent", key=key, body={"text": text},
                    effective_from=date(2026, 12, 3), needs_legal_ok=True,
                    reason="Update Vault consent wording approved by owner on 3 Dec 2026"))
    return created


def seed_consents_at_startup(db):
    """Start-up hook: idempotently create the Vault consent drafts.

    content_versions.created_by is NOT NULL and references admin_users, and there is
    no system admin row, so the drafts are attributed to the earliest owner (active, or
    invited: the first owner is only 'active' after their first sign-in, and the drafts must already be there
    when they sign in) while the audit entry records the system actor. With no owner at all, nothing
    is seeded; the next start-up, or POST /admin/api/content/seed, does it.
    """
    creator = db.scalar(select(AdminUser.id).where(AdminUser.role == "owner", AdminUser.status.in_(("active", "invited")))
        .order_by(AdminUser.created_at, AdminUser.id).limit(1))
    if creator is None:
        return []
    return seed_consents(db, None, created_by=creator)
