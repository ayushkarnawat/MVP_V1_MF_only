"""Seed disabled asset feature flags and shared reminder kinds."""
from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = "XXXX_gre_plumbing"
down_revision = "0084"
branch_labels = None
depends_on = None

_KINDS = (
    ("sgb_maturity", "SGB redemption reminder", False),
    ("asset_value_stale", "Property value update reminder", True),
    ("rent_renewal", "Rent renewal reminder", True),
    ("loan_balance_stale", "Loan balance update reminder", True),
)


def upgrade() -> None:
    flags = sa.table("feature_flags", sa.column("key", sa.String()), sa.column("environment", sa.String()),
        sa.column("on", sa.Boolean()), sa.column("allow_list", sa.JSON()),
        sa.column("set_by", sa.String()), sa.column("approved_by", sa.String()))
    op.bulk_insert(flags, [dict(key=key, environment=env, on=False, allow_list=[],
        set_by="seed", approved_by="seed") for key in ("gold", "real_estate")
        for env in ("local", "staging", "production")])
    kinds = sa.table("notification_kinds", sa.column("key", sa.String()), sa.column("label", sa.String()),
        sa.column("channels", sa.JSON()), sa.column("default_on", sa.JSON()), sa.column("can_turn_off", sa.Boolean()),
        sa.column("email_mode", sa.String()), sa.column("template_key", sa.String()), sa.column("sort_order", sa.Integer()))
    op.bulk_insert(kinds, [dict(key=key, label=label, channels=["in_app", "email"],
        default_on={"in_app": True, "email": email}, can_turn_off=True, email_mode="weekly_capped",
        template_key=key, sort_order=order) for order, (key, label, email) in enumerate(_KINDS, 20)])


def downgrade() -> None:
    keys = [key for key, _, _ in _KINDS]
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
    flags = sa.table("feature_flags", sa.column("key", sa.String()))
    bind.execute(flags.delete().where(flags.c.key.in_(("gold", "real_estate"))))
