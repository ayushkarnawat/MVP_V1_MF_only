"""Retire V1 scores and cached composite rankings."""

from alembic import op
import sqlalchemy as sa

# Numbered 9 Dec 2026: follows 0084 (Scorer V2 hold columns). Merged only after the staging checks pass.
revision = "0085"
down_revision = "0084"
branch_labels = None
depends_on = None


def _composite_payload(value):
    if isinstance(value, dict):
        return "composite_score" in value or any(_composite_payload(v) for v in value.values())
    if isinstance(value, list):
        return any(_composite_payload(v) for v in value)
    return False


def upgrade() -> None:
    sections = sa.table(
        "analytics_sections",
        sa.column("user_id", sa.Uuid()), sa.column("scope_key", sa.String()),
        sa.column("section", sa.String()), sa.column("payload", sa.JSON()),
    )
    bind = op.get_bind()
    for user_id, scope_key, payload in bind.execute(sa.select(
        sections.c.user_id, sections.c.scope_key, sections.c.payload,
    ).where(sections.c.section == "ranking")).all():
        if _composite_payload(payload):
            bind.execute(sections.delete().where(
                sections.c.user_id == user_id, sections.c.scope_key == scope_key,
                sections.c.section == "ranking",
            ))
    op.drop_table("fund_scores")


def downgrade() -> None:
    # Reversible only to an empty table: deleted scores and cached payloads are lost.
    op.create_table(
        "fund_scores",
        sa.Column("scheme_id", sa.Uuid(), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("risk_adjusted_tier", sa.Integer(), nullable=False),
        sa.Column("cost_adjustment", sa.Numeric(3, 2), nullable=False),
        sa.Column("final_score", sa.Numeric(5, 2), nullable=False),
        sa.PrimaryKeyConstraint("scheme_id", "computed_at"),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"]),
    )
