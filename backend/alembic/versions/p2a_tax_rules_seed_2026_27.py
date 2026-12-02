"""Seed v2026.1. D6 inputs remain marked CA placeholders, not approvals."""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal as D

from alembic import op
import sqlalchemy as sa

revision = "p2a_tax_rules_seed_2026_27"
down_revision = "p2a_tax_tables"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None

# Explicit plan values only. D6: these inputs still require the CA's confirmation.
CA_PLACEHOLDERS = ('stt_rate', 'stamp_duty_rate', 'elss_lock_in_years', 'surcharge_bands', 'slab_choices', 'surcharge_cap applicability to slab-taxed debt')


def upgrade():
    table = sa.Table('tax_rules', sa.MetaData(), sa.Column('id', sa.Uuid(), primary_key=True), autoload_with=op.get_bind())
    variants = [
        ('equity_oriented', None, None, 12, '0.20', '0.125'),
        ('specified', date(2023, 4, 1), None, None, None, None),
        ('specified', None, date(2023, 4, 1), 24, None, '0.125'),
        ('hybrid', None, None, 24, None, '0.125'),
        ('fof', None, None, 24, None, '0.125'),
        ('international', None, None, 24, None, '0.125'),
        ('gold', None, None, 12, None, '0.125'),
        ('income', None, None, None, None, None),
    ]
    for cls, bought_from, bought_before, months, st, lt in variants:
        equity = cls == 'equity_oriented'
        row = dict(id=uuid.uuid4(), tax_class=cls, tax_year='2026-27', version_no=1,
            version_label='v2026.1', effective_from=date(2026, 4, 1), status='active',
            bought_from=bought_from, bought_before=bought_before, long_term_after_months=months,
            stcg_rate=D(st) if st else None, ltcg_rate=D(lt) if lt else None,
            exemption_amount=D('125000') if equity else None,
            grandfather_date=date(2018, 1, 31) if equity else None,
            surcharge_cap=D('0.15'), cess=D('0.04'),
            stt_rate=D('0.00001') if equity else D('0'), stamp_duty_rate=D('0.00005'),
            elss_lock_in_years=3 if equity else None, stcg_section='196' if equity else None,
            ltcg_section='198' if equity else None,
            approval_note='approved by the CA, 1 Dec 2026; CA PLACEHOLDERS pending confirmation: ' + ', '.join(CA_PLACEHOLDERS),
            created_at=datetime.now(timezone.utc))
        if cls == 'income':
            row['slab_choices'] = {'new': ['0','0.05','0.10','0.15','0.20','0.25','0.30'], 'old': ['0','0.05','0.20','0.30']}
            row['surcharge_bands'] = {'up_to_50l': ['0','0'], '50l_1cr': ['0.10','0.10'], '1cr_2cr': ['0.15','0.15'], '2cr_5cr': ['0.25','0.25'], 'above_5cr': ['0.25','0.37']}
        op.get_bind().execute(table.insert().values(**row))


def downgrade():
    op.execute("DELETE FROM tax_rules WHERE version_label = 'v2026.1' AND tax_year = '2026-27'")
