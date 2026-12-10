"""Gold rate inputs and derived reference prices."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = 'XXXX_gre_metals'
down_revision = '0084'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('metal_rates',
        sa.Column('rate_date', sa.Date(), primary_key=True),
        sa.Column('metal', sa.String(), primary_key=True),
        sa.Column('purity_code', sa.String(), primary_key=True),
        sa.Column('method', sa.String(), primary_key=True),
        sa.Column('price_per_g', sa.Numeric(12, 4), nullable=False),
        sa.Column('inputs_count', sa.Integer(), nullable=False),
        sa.Column('spread_pct', sa.Numeric(12, 6), nullable=False),
        sa.Column('computed_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("metal IN ('gold','silver')", name='ck_metal_rates_metal'),
        sa.CheckConstraint("purity_code IN ('24k','22k','18k','14k')", name='ck_metal_rates_purity'),
        sa.CheckConstraint("method IN ('etf_nav_derived','ibja','admin_manual')", name='ck_metal_rates_method'))
    op.create_table('metal_rate_anchors',
        sa.Column('anchor_date', sa.Date(), primary_key=True),
        sa.Column('window_start', sa.Date(), primary_key=True),
        sa.Column('window_end', sa.Date(), primary_key=True),
        sa.Column('metal', sa.String(), primary_key=True),
        sa.Column('price_per_g_999', sa.Numeric(12, 4), primary_key=True),
        sa.Column('kind', sa.String(), primary_key=True),
        sa.Column('window_partial', sa.Boolean(), nullable=False),
        sa.Column('sgb_series_id', sa.Uuid(), nullable=True),
        sa.Column('source_url', sa.String(), nullable=False),
        sa.CheckConstraint("metal IN ('gold','silver')", name='ck_metal_anchors_metal'),
        sa.CheckConstraint("kind IN ('sgb_issue','sgb_premature_redemption','sgb_final_redemption','rbi_statistics','ibja_licensed')", name='ck_metal_anchors_kind'))
    op.create_table('gold_etf_backing',
        sa.Column('scheme_id', sa.Uuid(), sa.ForeignKey('schemes.id'), primary_key=True),
        sa.Column('as_of_date', sa.Date(), primary_key=True),
        sa.Column('kind', sa.String(), primary_key=True),
        sa.Column('grams_held', sa.Numeric(20, 4), nullable=True),
        sa.Column('fineness', sa.Numeric(8, 4), nullable=True),
        sa.Column('gold_value', sa.Numeric(20, 4), nullable=True),
        sa.Column('nav_on_date', sa.Numeric(14, 4), nullable=True),
        sa.Column('ratio', sa.Numeric(20, 8), nullable=False),
        sa.Column('disclosure_batch_id', sa.Uuid(), sa.ForeignKey('disclosure_batches.id', ondelete='SET NULL'), nullable=True),
        sa.CheckConstraint("kind IN ('rbi_anchor','disclosure_check')", name='ck_gold_backing_kind'))
    op.create_table('metal_rate_calibrations',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('as_of', sa.Date(), nullable=False),
        sa.Column('drift', sa.Numeric(20, 12), nullable=False),
        sa.Column('fit_inputs', sa.JSON().with_variant(JSONB(), 'postgresql'), nullable=False))
    op.create_index('ix_metal_rate_calibrations_as_of', 'metal_rate_calibrations', ['as_of'])


def downgrade() -> None:
    op.drop_index('ix_metal_rate_calibrations_as_of', table_name='metal_rate_calibrations')
    op.drop_table('metal_rate_calibrations')
    op.drop_table('gold_etf_backing')
    op.drop_table('metal_rate_anchors')
    op.drop_table('metal_rates')
