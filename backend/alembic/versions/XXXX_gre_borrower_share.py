"""Persist an optional family borrower share on linked loans."""
from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = "XXXX_gre_borrower_share"
down_revision = "0084"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("asset_liabilities") as batch:
        batch.add_column(sa.Column("borrower_share_pct", sa.Numeric(7, 4), nullable=True))
        batch.create_check_constraint("ck_asset_liabilities_borrower_share",
                                      "borrower_share_pct >= 0 AND borrower_share_pct <= 100")


def downgrade():
    with op.batch_alter_table("asset_liabilities") as batch:
        batch.drop_constraint("ck_asset_liabilities_borrower_share", type_="check")
        batch.drop_column("borrower_share_pct")
