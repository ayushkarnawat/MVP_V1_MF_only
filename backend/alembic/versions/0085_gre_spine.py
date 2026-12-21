"""Shared gold and real estate spine."""
from alembic import op
import sqlalchemy as sa

revision = "0085"
down_revision = "0084"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("assets",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("user_id", sa.Uuid, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("asset_class", sa.String, nullable=False),
        sa.Column("subtype", sa.String, nullable=False),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("status", sa.String, nullable=False),
        sa.Column("acquired_on", sa.Date, nullable=True),
        sa.Column("acquired_on_precision", sa.String, nullable=False),
        sa.Column("cost_basis_kind", sa.String, nullable=False),
        sa.Column("entry_precision", sa.String, nullable=False),
        sa.Column("source", sa.String, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("\"asset_class\" IN ('gold', 'real_estate')", name="ck_assets_asset_class"),
        sa.CheckConstraint("\"status\" IN ('active', 'past')", name="ck_assets_status"),
        sa.CheckConstraint("\"acquired_on_precision\" IN ('day', 'month', 'year')", name="ck_assets_acquired_on_precision"),
        sa.CheckConstraint("\"cost_basis_kind\" IN ('purchase', 'estimated_from_rate', 'gift_or_inheritance', 'unknown')", name="ck_assets_cost_basis_kind"),
        sa.CheckConstraint("\"entry_precision\" IN ('exact', 'rough')", name="ck_assets_entry_precision"),
        sa.CheckConstraint("\"source\" IN ('manual', 'import', 'mf_link', 'quick_capture')", name="ck_assets_source"),
    )
    op.create_index("ix_assets_user_id", "assets", ["user_id"])
    op.create_table("asset_owners",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("asset_id", sa.Uuid, sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("household_member_id", sa.Uuid, sa.ForeignKey("household_members.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("external_label", sa.String, nullable=True),
        sa.Column("share_pct", sa.Numeric(7, 4), nullable=False),
        sa.UniqueConstraint("asset_id", "household_member_id", name="uq_asset_owners_member"),
        sa.CheckConstraint("share_pct > 0 AND share_pct <= 100", name="ck_asset_owners_share"),
        sa.CheckConstraint("household_member_id IS NOT NULL OR (external_label IS NOT NULL AND length(trim(external_label)) > 0)", name="ck_asset_owners_identity"),
    )
    op.create_index("ix_asset_owners_asset_id", "asset_owners", ["asset_id"])
    op.create_index("ix_asset_owners_household_member_id", "asset_owners", ["household_member_id"])
    op.create_table("asset_cash_flows",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("asset_id", sa.Uuid, sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("flow_date", sa.Date, nullable=False),
        sa.Column("kind", sa.String, nullable=False),
        sa.Column("item_label", sa.String, nullable=True),
        sa.Column("quantity", sa.Numeric(18, 4), nullable=True),
        sa.Column("unit_price", sa.Numeric(18, 4), nullable=True),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("charges", sa.Numeric(18, 2), nullable=True),
        sa.Column("source", sa.String, nullable=False),
        sa.Column("is_estimate", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("note", sa.String, nullable=True),
        sa.CheckConstraint("\"kind\" IN ('purchase', 'sale', 'income', 'capital_cost', 'charge', 'redemption', 'exchange_out', 'exchange_in')", name="ck_asset_cash_flows_kind"),
        sa.CheckConstraint("\"source\" IN ('manual', 'import', 'schedule', 'rbi_notice', 'rent_ledger', 'estimate')", name="ck_asset_cash_flows_source"),
    )
    op.create_index("ix_asset_cash_flows_asset_date", "asset_cash_flows", ["asset_id", "flow_date"])
    op.create_table("asset_valuations",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("asset_id", sa.Uuid, sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("as_of", sa.Date, nullable=False),
        sa.Column("value", sa.Numeric(18, 2), nullable=False),
        sa.Column("source", sa.String, nullable=False),
        sa.Column("note", sa.String, nullable=True),
        sa.Column("entered_by", sa.Uuid, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("\"source\" IN ('purchase', 'self', 'broker', 'valuation_report', 'ready_reckoner', 'index_estimate_accepted', 'rate_per_sqft', 'jeweller_quote', 'manual_override')", name="ck_asset_valuations_source"),
    )
    op.create_index("ix_asset_valuations_asset_id", "asset_valuations", ["asset_id"])
    op.create_table("asset_liabilities",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("asset_id", sa.Uuid, sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("lender", sa.String, nullable=True),
        sa.Column("original_amount", sa.Numeric(18, 2), nullable=True),
        sa.Column("start_date", sa.Date, nullable=True),
        sa.Column("rate_pct", sa.Numeric(9, 6), nullable=True),
        sa.Column("tenure_months", sa.Integer, nullable=True),
        sa.Column("emi", sa.Numeric(18, 2), nullable=True),
        sa.Column("kind", sa.String, nullable=False),
        sa.Column("closed_on", sa.Date, nullable=True),
        sa.CheckConstraint("\"kind\" IN ('home_loan', 'top_up', 'lap', 'gold_loan')", name="ck_asset_liabilities_kind"),
    )
    op.create_index("ix_asset_liabilities_asset_id", "asset_liabilities", ["asset_id"])
    op.create_table("liability_balances",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("liability_id", sa.Uuid, sa.ForeignKey("asset_liabilities.id"), nullable=False),
        sa.Column("as_on", sa.Date, nullable=False),
        sa.Column("outstanding", sa.Numeric(18, 2), nullable=False),
        sa.Column("source", sa.String, nullable=False),
        sa.CheckConstraint("\"source\" IN ('manual', 'estimate', 'certificate', 'bank_feed')", name="ck_liability_balances_source"),
    )
    op.create_index("ix_liability_balances_liability_id", "liability_balances", ["liability_id"])
    op.create_table("gold_details",
        sa.Column("asset_id", sa.Uuid, sa.ForeignKey("assets.id"), primary_key=True),
        sa.Column("gold_type", sa.String, nullable=False),
        sa.Column("scheme_id", sa.Uuid, sa.ForeignKey("schemes.id"), nullable=True),
        sa.Column("isin", sa.String, nullable=True),
        sa.Column("sgb_series_id", sa.Uuid, nullable=True),
        sa.Column("held_in", sa.String, nullable=True),
        sa.Column("form", sa.String, nullable=True),
        sa.Column("purity_code", sa.String, nullable=True),
        sa.Column("gross_weight_g", sa.Numeric(18, 4), nullable=True),
        sa.Column("fine_weight_g", sa.Numeric(18, 4), nullable=True),
        sa.Column("making_charges", sa.Numeric(18, 2), nullable=True),
        sa.Column("huid", sa.String, nullable=True),
        sa.Column("item_preset", sa.String, nullable=True),
        sa.Column("bought_online_discount", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("pledged", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("joint_note", sa.String, nullable=True),
        sa.CheckConstraint("\"held_in\" IN ('demat', 'rbi_retail_direct', 'bank', 'mf_folio', 'locker_home', 'bank_locker')", name="ck_gold_details_held_in"),
        sa.CheckConstraint("\"form\" IN ('jewellery', 'coin', 'bar', 'mixed')", name="ck_gold_details_form"),
        sa.CheckConstraint("\"purity_code\" IN ('24k', '22k', '18k', '14k')", name="ck_gold_details_purity_code"),
    )
    op.create_table("property_details",
        sa.Column("asset_id", sa.Uuid, sa.ForeignKey("assets.id"), primary_key=True),
        sa.Column("group", sa.String, nullable=True),
        sa.Column("type", sa.String, nullable=True),
        sa.Column("occupancy", sa.String, nullable=True),
        sa.Column("pin", sa.String, nullable=True),
        sa.Column("locality", sa.String, nullable=True),
        sa.Column("city", sa.String, nullable=True),
        sa.Column("district", sa.String, nullable=True),
        sa.Column("state_code", sa.String, nullable=True),
        sa.Column("area_sqft", sa.Numeric(18, 4), nullable=True),
        sa.Column("area_basis", sa.String, nullable=True),
        sa.Column("display_unit", sa.String, nullable=True),
        sa.Column("possession_status", sa.String, nullable=True),
        sa.Column("tenure", sa.String, nullable=True),
        sa.Column("rr_zone_ref", sa.Uuid, nullable=True),
        sa.Column("value_mode", sa.String, nullable=True),
        sa.CheckConstraint("\"area_basis\" IN ('carpet', 'built_up', 'super_built_up', 'plot')", name="ck_property_details_area_basis"),
        sa.CheckConstraint("\"tenure\" IN ('freehold', 'leasehold')", name="ck_property_details_tenure"),
        sa.CheckConstraint("\"value_mode\" IN ('follow_index', 'fixed')", name="ck_property_details_value_mode"),
    )
    op.create_table("property_recurring_items",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("asset_id", sa.Uuid, sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("kind", sa.String, nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("frequency", sa.String, nullable=False),
        sa.Column("from_date", sa.Date, nullable=False),
        sa.Column("to_date", sa.Date, nullable=True),
        sa.Column("deposit", sa.Numeric(18, 2), nullable=True),
        sa.Column("escalation_pct", sa.Numeric(9, 6), nullable=True),
        sa.Column("renewal_months", sa.Integer, nullable=False, server_default="11"),
        sa.Column("vacancy_months_per_year", sa.Integer, nullable=False, server_default="0"),
        sa.CheckConstraint("\"kind\" IN ('rent', 'maintenance', 'property_tax', 'insurance', 'repairs')", name="ck_property_recurring_items_kind"),
        sa.CheckConstraint("\"frequency\" IN ('monthly', 'annual')", name="ck_property_recurring_items_frequency"),
    )
    op.create_index("ix_property_recurring_items_asset_id", "property_recurring_items", ["asset_id"])
    op.create_table("property_reference_values",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("asset_id", sa.Uuid, sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("rate", sa.Numeric(18, 2), nullable=False),
        sa.Column("unit", sa.String, nullable=False),
        sa.Column("area_basis", sa.String, nullable=False),
        sa.Column("year", sa.Integer, nullable=False),
        sa.Column("zone_label", sa.String, nullable=True),
        sa.Column("source_label", sa.String, nullable=True),
        sa.CheckConstraint("\"area_basis\" IN ('carpet', 'built_up', 'super_built_up', 'plot')", name="ck_property_reference_values_area_basis"),
    )
    op.create_index("ix_property_reference_values_asset_id", "property_reference_values", ["asset_id"])


def downgrade():
    op.drop_table("property_reference_values")
    op.drop_table("property_recurring_items")
    op.drop_table("property_details")
    op.drop_table("gold_details")
    op.drop_table("liability_balances")
    op.drop_table("asset_liabilities")
    op.drop_table("asset_valuations")
    op.drop_table("asset_cash_flows")
    op.drop_table("asset_owners")
    op.drop_table("assets")
