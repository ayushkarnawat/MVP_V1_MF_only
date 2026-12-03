"""Add updated Vault consent drafts without changing historical versions.

Numbered and chained at merge. Owner approved the wording on 3 Dec 2026;
the existing approval/publication workflow still applies.
"""
import hashlib
from datetime import date
from uuid import uuid4

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "p2_b2_vault_consent_wording"  # NUMBERED AT MERGE
down_revision = "p1ad2_admin_modules"  # CHAINED AT MERGE
branch_labels = None
depends_on = None

# Frozen migration data: never import mutable application consent copy here.
TEXT = {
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
LEGACY_SHA256 = {
    "vault_storing": "835b8ab8202b61784840bb13eaf99a1c9e9e8773362468e169625df91d6c76de",
    "vault_forwarding": "3844261fe0716ecd2bf2af9bb2a0f323e0d22a12cc080b2513ab99b50073b4ac",
}


def upgrade() -> None:
    connection = op.get_bind()
    versions = sa.table("content_versions",
        sa.column("id", sa.Uuid()), sa.column("kind", sa.String()), sa.column("key", sa.String()),
        sa.column("version", sa.Integer()), sa.column("body", sa.JSON().with_variant(JSONB(), "postgresql")),
        sa.column("status", sa.String()), sa.column("needs_legal_ok", sa.Boolean()),
        sa.column("effective_from", sa.Date()), sa.column("created_by", sa.Uuid()),
        sa.column("approved_by", sa.Uuid()), sa.column("published_at", sa.DateTime(timezone=True)))
    for key, text in TEXT.items():
        latest = connection.execute(sa.select(versions).where(versions.c.kind == "consent", versions.c.key == key)
            .order_by(versions.c.version.desc()).limit(1)).mappings().first()
        if latest is None:
            # Fresh installs get the updated v1 from the normal admin seed.
            continue
        body = latest["body"]
        if not isinstance(body, dict) or set(body) != {"text"} or not isinstance(body["text"], str):
            continue
        if hashlib.sha256(body["text"].encode()).hexdigest() != LEGACY_SHA256[key]:
            # Do not replace a custom draft or create the same update twice.
            continue
        connection.execute(versions.insert().values(id=uuid4(), kind="consent", key=key,
            version=latest["version"] + 1, body={"text": text}, status="draft", needs_legal_ok=True,
            effective_from=date(2026, 12, 3), created_by=latest["created_by"],
            approved_by=None, published_at=None))


def downgrade() -> None:
    # Consent versions may have been published/accepted since upgrade. Retain
    # the text those acceptance hashes refer to, including on rollback.
    pass
