"""Dated stamp-duty rule provenance and sign-off gate."""
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from alembic import op
import sqlalchemy as sa

revision = "0099"
down_revision = "0098"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("stamp_duty_rules", sa.Column(
        "needs_signoff", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("stamp_duty_rules", sa.Column(
        "source_kind", sa.Text(), nullable=False, server_default="third_party"))
    bind = op.get_bind()
    rules = sa.Table("stamp_duty_rules", sa.MetaData(), autoload_with=bind)
    rules.c.id.type = sa.Uuid()
    seed_path = Path(__file__).resolve().parents[2] / "data" / "stamp_duty_rules.json"
    for row in json.loads(seed_path.read_text(encoding="utf-8")):
        key = {name: row[name] for name in ("state_code", "property_kind", "area_kind", "buyer_kind")}
        values = {name: value for name, value in row.items() if name not in key}
        values["effective_from"] = date.fromisoformat(values["effective_from"])
        for name in ("duty_pct", "cess_pct", "registration_pct", "registration_cap"):
            values[name] = Decimal(values[name]) if values[name] is not None else None
        match = sa.and_(*(rules.c[name] == value for name, value in key.items()))
        if bind.scalar(sa.select(rules.c.id).where(match)) is None:
            bind.execute(rules.insert().values(id=uuid4(), **key, **values))
        else:
            bind.execute(rules.update().where(match).values(**values))


def downgrade() -> None:
    # The refreshed reference data is intentionally not restored.
    op.drop_column("stamp_duty_rules", "source_kind")
    op.drop_column("stamp_duty_rules", "needs_signoff")
