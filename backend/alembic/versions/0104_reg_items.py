"""Rule radar notices and the known statement-reader release."""
from datetime import date, datetime, timezone

from alembic import op
import sqlalchemy as sa

revision = '0104'
down_revision = '0103'
branch_labels = None
depends_on = None

_MESSAGES = {
    '2027-01-04': 'Add AMFI’s 31 December large, mid and small cap list\n1. Add the address and row count of the new list in amfi_market_cap_client.py. 2. Deploy. Until then the job fails and emails every morning from 1 to 15 January.',
    '2027-02-01': 'Budget day: compare with our tax rules\n1. Compare the speech with: capital gains rates, exemption, holding periods, cess, surcharge, stamp duty. 2. Write drafts in Admin, Tax rules. 3. Activate nothing until it is law.',
    '2027-02-15': 'Advertisement code and data protection: ask the lawyer\n1. Does SEBI’s common advertisement code, from 8 April 2027, cover us? 2. Do the data protection rules, from mid-May 2027, and what must change?',
    '2027-03-15': 'Tax rules for the new year reviewed and tested\nThe rules that start on 1 April are drafted, reviewed, and their test cases pass.',
    '2027-04-05': 'Yearly look at property stamp duty and ready-reckoner rates\nStates have no common page. Compare data/stamp_duty_rules.json with each state’s own site.',
    '2027-05-03': 'Last check before the data protection duties start\nThe full duties start in mid-May 2027. Check consent, privacy requests and the lawyer’s answers.',
    '2027-07-05': 'Add AMFI’s 30 June large, mid and small cap list\nAs on 4 January, for the list of 30 June.',
    '2027-12-06': 'Add next year’s dates to this list\nWrite a migration with the dates for 2028.',
}


def _reminders() -> sa.TableClause:
    return sa.table('admin_reminders', sa.column('key', sa.Text()), sa.column('message', sa.Text()),
                    sa.column('earliest_date', sa.Date()), sa.column('condition_key', sa.Text()),
                    sa.column('recipient', sa.Text()))


def upgrade() -> None:
    table = op.create_table(
        'reg_items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('source', sa.String(80), nullable=False),
        sa.Column('address', sa.String(1000), nullable=False),
        sa.Column('title', sa.Text(), nullable=False),
        sa.Column('published', sa.Date()),
        sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('baseline', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('emailed_at', sa.DateTime(timezone=True)),
        sa.Column('words', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('areas', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('dates_found', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('pdf_url', sa.String(1000)),
        sa.Column('pages', sa.Integer()),
        sa.Column('document_text', sa.Text()),
        sa.Column('status', sa.String(20), nullable=False, server_default='new'),
        sa.Column('deadline', sa.Date()),
        sa.Column('decided_by', sa.Uuid(), sa.ForeignKey('admin_users.id')),
        sa.Column('decided_at', sa.DateTime(timezone=True)),
        sa.Column('note', sa.Text()),
        sa.CheckConstraint("status IN ('new','not_relevant','noted','action','done')", name='ck_reg_items_status'),
    )
    op.create_index('ix_reg_items_address', 'reg_items', ['address'], unique=True)
    op.create_index('ix_reg_items_status_published', 'reg_items', ['status', 'published'])
    op.bulk_insert(table, [dict(source='package', address='pypi:casparser==1.5.0', title='casparser 1.5.0',
                               first_seen=datetime.now(timezone.utc), baseline=True, status='noted',
                               words=[], areas=[], dates_found=[], note='Tested on 26 Dec 2026: stay on 1.3.0')])
    op.bulk_insert(_reminders(), [
        dict(key=f'radar-date-{day}', message=message, earliest_date=date.fromisoformat(day),
             condition_key='always', recipient='team') for day, message in _MESSAGES.items()
    ])


def downgrade() -> None:
    reminders = _reminders()
    op.execute(reminders.delete().where(reminders.c.key.in_([f'radar-date-{day}' for day in _MESSAGES])))
    # Reminders of single items go with their items: ids start again after a new upgrade.
    op.execute(reminders.delete().where(reminders.c.key.like('radar-item-%')))
    op.drop_table('reg_items')
