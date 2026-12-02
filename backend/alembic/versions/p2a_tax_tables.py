"""Add tax rules, profiles, scheme class storage and TDS."""
from alembic import op
import sqlalchemy as sa

revision = "p2a_tax_tables"
down_revision = "p1ad2_admin_modules"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None

_TYPES = ('purchase','purchase_sip','redemption','switch_in','switch_out','dividend_payout','dividend_reinvest','segregation','stt','stamp_duty','misc','opening_balance','reversal','gift_in','gift_out','bonus')


def _transaction_check(values):
    op.execute("ALTER TABLE transactions DROP CONSTRAINT IF EXISTS transactions_type_check")
    op.execute("ALTER TABLE transactions ADD CONSTRAINT transactions_type_check CHECK (type IN (" + ','.join(repr(v) for v in values) + "))")


def upgrade():
    op.add_column('schemes', sa.Column('tax_class', sa.String(32)))
    op.add_column('schemes', sa.Column('tax_class_override', sa.String(32)))
    columns = [sa.Column('id', sa.Uuid(), primary_key=True)]
    columns += [sa.Column(n, t, nullable=False) for n, t in (
        ('tax_class', sa.String(32)), ('tax_year', sa.String(9)), ('version_no', sa.Integer()),
        ('version_label', sa.String(32)), ('effective_from', sa.Date()),
        ('status', sa.String(8)), ('created_at', sa.DateTime(timezone=True)))]
    columns += [sa.Column(n, sa.Date()) for n in ('effective_to','bought_from','bought_before','grandfather_date')]
    columns += [sa.Column(n, sa.Integer()) for n in ('long_term_after_months','elss_lock_in_years')]
    columns += [sa.Column(n, sa.Numeric(9, 6)) for n in ('stcg_rate','ltcg_rate','surcharge_cap','cess','stt_rate','stamp_duty_rate')]
    columns += [sa.Column('exemption_amount', sa.Numeric(18, 2))]
    columns += [sa.Column(n, sa.String(32)) for n in ('stcg_section','ltcg_section')]
    columns += [sa.Column(n, sa.String()) for n in ('approval_note','send_back_note')]
    columns += [sa.Column(n, sa.JSON()) for n in ('surcharge_bands','slab_choices')]
    columns += [sa.Column(n, sa.Uuid(), sa.ForeignKey('admin_users.id')) for n in ('drafted_by','approved_by','activated_by')]
    columns += [sa.Column(n, sa.DateTime(timezone=True)) for n in ('approved_on','activated_on')]
    op.create_table('tax_rules', *columns,
        sa.CheckConstraint("tax_class IN ('equity_oriented','specified','other_debt','hybrid','fof','gold','international','other','income')", name='ck_tax_rules_class'),
        sa.CheckConstraint("status IN ('draft','approved','active','retired')", name='ck_tax_rules_status'),
        sa.CheckConstraint('effective_to IS NULL OR effective_to >= effective_from', name='ck_tax_rules_dates'),
        sa.CheckConstraint('bought_before IS NULL OR bought_from IS NULL OR bought_before > bought_from', name='ck_tax_rules_purchase_dates'))
    op.create_table('member_tax_profiles',
        sa.Column('member_id', sa.Uuid(), sa.ForeignKey('household_members.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('regime', sa.String(3)), sa.Column('slab_rate', sa.Numeric(9, 6)),
        sa.Column('income_band', sa.String(16)), sa.Column('residency', sa.String(8)),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("regime IN ('new','old')", name='ck_tax_profiles_regime'),
        sa.CheckConstraint("income_band IN ('up_to_50l','50l_1cr','1cr_2cr','2cr_5cr','above_5cr')", name='ck_tax_profiles_band'),
        sa.CheckConstraint("residency IN ('resident','nri')", name='ck_tax_profiles_residency'))
    if op.get_bind().dialect.name == 'postgresql':
        _transaction_check((*_TYPES, 'tds'))
        op.execute("""DO $$ BEGIN
          IF EXISTS (SELECT 1 FROM pg_type WHERE typname = 'transactiontype') THEN
            ALTER TYPE transactiontype ADD VALUE IF NOT EXISTS 'tds';
          END IF;
        END $$;""")


def downgrade():
    op.execute("DELETE FROM transactions WHERE type = 'tds'")
    if op.get_bind().dialect.name == 'postgresql':
        _transaction_check(_TYPES)
    op.drop_table('member_tax_profiles')
    op.drop_table('tax_rules')
    op.drop_column('schemes', 'tax_class_override')
    op.drop_column('schemes', 'tax_class')
