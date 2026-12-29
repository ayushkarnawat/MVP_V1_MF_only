"""Mira schema, part 4."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0108"
down_revision = "0107"
branch_labels = None
depends_on = None
JSON_TYPE = sa.JSON().with_variant(JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table("mira_memories",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("text_encrypted", sa.Text(), nullable=False),
        sa.Column("source_turn_id", sa.Uuid(), sa.ForeignKey("mira_turns.id", ondelete="SET NULL"), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("kind IN ('name','tax','limit','goal','style')", name="ck_mira_memory_kind"),
    )
    op.create_table("mira_watches",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("member_id", sa.Uuid(), sa.ForeignKey("household_members.id", ondelete="CASCADE"), nullable=True),
        sa.Column("skill_key", sa.Text(), nullable=False),
        sa.Column("inputs", JSON_TYPE, nullable=False, server_default=sa.text("'{}'")),
        sa.Column("condition", JSON_TYPE, nullable=False, server_default=sa.text("'{}'")),
        sa.Column("active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_fired_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table("user_reminders",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("member_id", sa.Uuid(), sa.ForeignKey("household_members.id", ondelete="CASCADE"), nullable=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("link", sa.Text(), nullable=True),
        sa.Column("next_on", sa.Date(), nullable=False),
        sa.Column("repeat", sa.Text(), nullable=True),
        sa.Column("channels", JSON_TYPE, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("active", sa.Boolean(), nullable=False, server_default="true"),
    )
    op.create_table("mira_briefings",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("since", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("until", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("facts_json", JSON_TYPE, nullable=False, server_default=sa.text("'{}'")),
        sa.Column("text_encrypted", sa.Text(), nullable=True),
        sa.Column("model", sa.Text(), nullable=True),
        sa.Column("shown_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reaction", sa.Text(), nullable=True),
    )
    op.create_table("mira_world_events",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("moves_json", JSON_TYPE, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("source_urls", JSON_TYPE, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("tags", JSON_TYPE, nullable=False, server_default=sa.text("'[]'")),
    )
    op.create_table("mira_goal_profiles",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("member_id", sa.Uuid(), sa.ForeignKey("household_members.id", ondelete="CASCADE"), nullable=True),
        sa.Column("goal", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("amount", sa.Numeric(24, 8), nullable=True),
        sa.Column("target_date", sa.Date(), nullable=True),
        sa.Column("movable", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("included", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("comfort", sa.Text(), nullable=True),
        sa.Column("emergency_months", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table("mira_suggestions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("scheme_id", sa.Uuid(), sa.ForeignKey("schemes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("amount", sa.Numeric(24, 8), nullable=True),
        sa.Column("reasons_json", JSON_TYPE, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("risks_json", JSON_TYPE, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("rule_version", sa.Text(), nullable=False),
        sa.Column("score_as_of", sa.Date(), nullable=True),
        sa.Column("reaction", sa.Text(), nullable=True),
        sa.Column("later_result_json", JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table("mira_investigations",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("briefing_id", sa.Uuid(), sa.ForeignKey("mira_briefings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recipe", sa.Text(), nullable=False),
        sa.Column("guesses_json", JSON_TYPE, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("checks_json", JSON_TYPE, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("open_points", JSON_TYPE, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("later_result", JSON_TYPE, nullable=True),
    )
    for table in ("mira_memories", "mira_watches", "user_reminders", "mira_briefings", "mira_goal_profiles", "mira_suggestions"):
        op.create_index(f"ix_{table}_user_id", table, ["user_id"])
    op.create_index("ix_mira_investigations_briefing_id", "mira_investigations", ["briefing_id"])


def downgrade() -> None:
    op.drop_table("mira_investigations")
    op.drop_table("mira_suggestions")
    op.drop_table("mira_goal_profiles")
    op.drop_table("mira_world_events")
    op.drop_table("mira_briefings")
    op.drop_table("user_reminders")
    op.drop_table("mira_watches")
    op.drop_table("mira_memories")
