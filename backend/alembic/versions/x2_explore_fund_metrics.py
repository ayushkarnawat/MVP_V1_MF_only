"""Create the empty reference-data Explore metrics table."""
from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = "x2_explore_fund_metrics"
down_revision = "0076"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "explore_fund_metrics",
        sa.Column('scheme_id', sa.Uuid(), sa.ForeignKey('schemes.id'), primary_key=True, nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('base_name', sa.Text(), nullable=True),
        sa.Column('amc_name', sa.Text(), nullable=False),
        sa.Column('category_key', sa.Text(), nullable=True),
        sa.Column('category_raw', sa.Text(), nullable=True),
        sa.Column('plan_type', sa.Text(), nullable=True),
        sa.Column('option_kind', sa.Text(), nullable=True),
        sa.Column('idcw_frequency', sa.Text(), nullable=True),
        sa.Column('isin', sa.Text(), nullable=True),
        sa.Column('isin_reinvest', sa.Text(), nullable=True),
        sa.Column('amfi_code', sa.Text(), nullable=True),
        sa.Column('search_key', sa.Text(), nullable=True),
        sa.Column('family_key', sa.Text(), nullable=True),
        sa.Column('is_live', sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column('is_index_fund', sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column('eligibility', sa.Text(), nullable=False),
        sa.Column('nav', sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column('nav_date', sa.Date(), nullable=True),
        sa.Column('first_nav_date', sa.Date(), nullable=True),
        sa.Column('history_days', sa.Integer(), nullable=True),
        sa.Column('nav_stale_days', sa.Integer(), nullable=True),
        sa.Column('ret_1d', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('ret_1m', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('ret_3m', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('ret_6m', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('ret_1y', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('ret_3y', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('ret_5y', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('ret_since_inception', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('anchor_1m', sa.Date(), nullable=True),
        sa.Column('anchor_3m', sa.Date(), nullable=True),
        sa.Column('anchor_6m', sa.Date(), nullable=True),
        sa.Column('anchor_1y', sa.Date(), nullable=True),
        sa.Column('anchor_3y', sa.Date(), nullable=True),
        sa.Column('anchor_5y', sa.Date(), nullable=True),
        sa.Column('anchor_since_inception', sa.Date(), nullable=True),
        sa.Column('volatility_3y', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('max_drawdown_3y', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('sharpe_3y', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('beta_3y', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('downside_dev', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('risk_window_start', sa.Date(), nullable=True),
        sa.Column('risk_window_end', sa.Date(), nullable=True),
        sa.Column('risk_points', sa.Integer(), nullable=True),
        sa.Column('risk_free_rate', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('ter', sa.Numeric(precision=20, scale=4), nullable=True),
        sa.Column('ter_period', sa.Date(), nullable=True),
        sa.Column('ter_gap_bps', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('aum', sa.Numeric(precision=20, scale=4), nullable=True),
        sa.Column('aum_period', sa.Date(), nullable=True),
        sa.Column('score', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('band', sa.Text(), nullable=True),
        sa.Column('return_percentile', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('consistency_percentile', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('downside_risk_percentile', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('risk_adjusted_percentile', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('upside_participation_percentile', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('valuation_percentile', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('cost_efficiency_percentile', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('flags', sa.JSON(), nullable=True),
        sa.Column('score_as_of', sa.Date(), nullable=True),
        sa.Column('not_scored_reason', sa.Text(), nullable=True),
        sa.Column('cat_rank', sa.Integer(), nullable=True),
        sa.Column('cat_size', sa.Integer(), nullable=True),
        sa.Column('rank_1y', sa.Integer(), nullable=True),
        sa.Column('rank_3y', sa.Integer(), nullable=True),
        sa.Column('rank_5y', sa.Integer(), nullable=True),
        sa.Column('rank_1y_total', sa.Integer(), nullable=True),
        sa.Column('rank_3y_total', sa.Integer(), nullable=True),
        sa.Column('rank_5y_total', sa.Integer(), nullable=True),
        sa.Column('peer_flag', sa.Text(), nullable=True),
        sa.Column('manager_names', sa.JSON(), nullable=True),
        sa.Column('manager_since', sa.Date(), nullable=True),
        sa.Column('manager_count', sa.Integer(), nullable=True),
        sa.Column('longest_tenure_years', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('manager_ref_period', sa.Date(), nullable=True),
        sa.Column('holdings_as_of', sa.Date(), nullable=True),
        sa.Column('stock_count', sa.Integer(), nullable=True),
        sa.Column('top10_weight', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('equity_pct', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('large_cap_pct', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('mid_cap_pct', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('small_cap_pct', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('pe', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('pb', sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column('pe_basis', sa.Text(), nullable=True),
        sa.Column('pb_basis', sa.Text(), nullable=True),
        sa.Column('missing_inputs', sa.JSON(), nullable=True),
        sa.Column('benchmark_key', sa.Text(), nullable=True),
        sa.Column('similar_ids', sa.JSON(), nullable=True),
        sa.Column('computed_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('source_nav_date', sa.Date(), nullable=True),
        sa.Column('formula_version', sa.Text(), nullable=False),
    )
    op.create_index(
        "ix_explore_fund_metrics_category_plan", "explore_fund_metrics", ["category_key", "plan_type"],
        postgresql_where=sa.text("is_live AND eligibility = 'ok'"),
        sqlite_where=sa.text("is_live AND eligibility = 'ok'"),
    )
    op.create_index("ix_explore_fund_metrics_amc_plan", "explore_fund_metrics", ["amc_name", "plan_type"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE INDEX IF NOT EXISTS ix_explore_fund_metrics_search_key_trgm "
                   "ON explore_fund_metrics USING gin (search_key gin_trgm_ops)")
        op.execute("CREATE INDEX IF NOT EXISTS ix_explore_fund_metrics_search_key_prefix "
                   "ON explore_fund_metrics (search_key text_pattern_ops)")


def downgrade() -> None:
    op.drop_table("explore_fund_metrics")
