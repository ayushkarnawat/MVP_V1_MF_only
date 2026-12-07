"""Account watchlist and switchable notification categories."""
from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = "x2_user_watchlist"
down_revision = "0079"
branch_labels = None
depends_on = None

_KINDS = (
    ("watchlist_manager_change", "Watchlist fund manager changed"),
    ("watchlist_cost_change", "Watchlist fund cost changed"),
    ("watchlist_exit_load_change", "Watchlist exit load changed"),
    ("watchlist_big_portfolio_change", "Watchlist fund portfolio changed"),
    ("watchlist_month_published", "Watchlist fund month published"),
)


def upgrade() -> None:
    op.create_table("user_watchlist",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("scheme_id", sa.Uuid(), sa.ForeignKey("schemes.id"), primary_key=True),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("alerts", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    kinds = sa.table("notification_kinds", sa.column("key", sa.String()), sa.column("label", sa.String()),
        sa.column("channels", sa.JSON()), sa.column("default_on", sa.JSON()), sa.column("can_turn_off", sa.Boolean()),
        sa.column("email_mode", sa.String()), sa.column("template_key", sa.String()), sa.column("sort_order", sa.Integer()))
    op.bulk_insert(kinds, [dict(key=key, label=label, channels=["in_app", "email"],
        default_on={"in_app": True, "email": False}, can_turn_off=True, email_mode="digest",
        template_key=key, sort_order=order) for order, (key, label) in enumerate(_KINDS, 15)])


def downgrade() -> None:
    keys = [key for key, _ in _KINDS]
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if {"email_events", "notification_deliveries"} <= tables:
        deliveries = sa.table("notification_deliveries", sa.column("id", sa.Uuid()), sa.column("kind", sa.String()))
        events = sa.table("email_events", sa.column("delivery_id", sa.Uuid()))
        bind.execute(events.delete().where(events.c.delivery_id.in_(sa.select(deliveries.c.id).where(deliveries.c.kind.in_(keys)))))
    for name in ("notification_deliveries", "notifications", "notification_preferences", "notification_kinds"):
        if name not in tables:
            continue
        table = sa.table(name, sa.column("key" if name == "notification_kinds" else "kind", sa.String()))
        column = table.c.key if name == "notification_kinds" else table.c.kind
        bind.execute(table.delete().where(column.in_(keys)))
    op.drop_table("user_watchlist")
