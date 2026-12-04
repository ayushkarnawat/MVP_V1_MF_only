"""Nullable bond attributes and additional reported debt metrics."""
from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = "debt_p1"
down_revision = "0069"
branch_labels = None
depends_on = None

_OLD_METRIC = "metric IN ('pe', 'pb')"
_OLD_METHOD = "method IN ('harmonic', 'weighted_average', 'not_stated')"
_METRIC = (
    "metric IN ('pe', 'pb', 'portfolio_ytm', 'modified_duration', "
    "'macaulay_duration', 'average_maturity', 'prc_rate_class', 'prc_credit_class', 'riskometer')"
)
_METHOD = "method IN ('harmonic', 'weighted_average', 'not_stated', 'file_footer', 'factsheet', 'computed')"


def _replace_checks(metric: str, method: str) -> None:
    # Batch mode rebuilds SQLite tables; Postgres emits ALTER TABLE statements.
    with op.batch_alter_table("scheme_reported_valuation") as batch:
        batch.drop_constraint("ck_scheme_reported_valuation_metric", type_="check")
        batch.drop_constraint("ck_scheme_reported_valuation_method", type_="check")
        batch.create_check_constraint("ck_scheme_reported_valuation_metric", metric)
        batch.create_check_constraint("ck_scheme_reported_valuation_method", method)


def upgrade() -> None:
    with op.batch_alter_table("scheme_holdings") as batch:
        batch.add_column(sa.Column("rating_raw", sa.Text(), nullable=True))
        batch.add_column(sa.Column("rating_bucket", sa.Text(), nullable=True))
        batch.add_column(sa.Column("ytm", sa.Numeric(8, 4), nullable=True))
        batch.add_column(sa.Column("maturity_date", sa.Date(), nullable=True))
        batch.add_column(sa.Column("instrument_kind", sa.Text(), nullable=True))
    _replace_checks(_METRIC, _METHOD)


def downgrade() -> None:
    # Do not silently delete published metrics to restore the older constraints.
    incompatible = op.get_bind().execute(sa.text(
        f"SELECT count(*) FROM scheme_reported_valuation WHERE NOT ({_OLD_METRIC}) OR NOT ({_OLD_METHOD})"
    )).scalar_one()
    if incompatible:
        raise RuntimeError("debt P1 downgrade would discard debt metrics; remove them explicitly first")
    _replace_checks(_OLD_METRIC, _OLD_METHOD)
    with op.batch_alter_table("scheme_holdings") as batch:
        for name in ("instrument_kind", "maturity_date", "ytm", "rating_bucket", "rating_raw"):
            batch.drop_column(name)
