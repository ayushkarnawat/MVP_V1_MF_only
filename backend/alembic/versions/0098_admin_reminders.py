"""One-off admin reminders for the Scorer insight-line check."""
from datetime import date

from alembic import op
import sqlalchemy as sa

revision = "0098"
down_revision = "0097"
branch_labels = None
depends_on = None


def upgrade() -> None:
    reminders = op.create_table(
        "admin_reminders",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), primary_key=True, autoincrement=True),
        sa.Column("key", sa.Text(), nullable=False, unique=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("earliest_date", sa.Date(), nullable=False),
        sa.Column("condition_key", sa.Text(), nullable=False),
        sa.Column("recipient", sa.Text(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.bulk_insert(reminders, [
        dict(key="scorer-insight-line", earliest_date=date(2027, 1, 16),
             condition_key="published_score_months>=2", recipient="owner",
             message='The second month of Scorer V2 scores (31 Dec 2026) was published on 22 Jan 2027. '
                     'The "Moved from … to …" line could not be tested before because only one month existed.\n\n'
                     'Please check (about 10 minutes):\n'
                     '1. Fund page, Insights: a fund whose band changed shows "Score rose/fell from … to … this month".\n'
                     '2. Home: a fund that dropped a band shows a "Worth a look" card.\n'
                     '3. Fund scores table: the Change column has numbers, not dashes.\n'
                     '4. Admin, Scorer review: funds that moved more than 15 points are listed.\n\n'
                     'Full steps: Part 8, row SC-08 of the manual QA guide. Reply to this email with Pass, Fail or notes.'),
        dict(key="scorer-insight-line-late", earliest_date=date(2027, 1, 25),
             condition_key="published_score_months<2", recipient="owner",
             message="the second month is not published; ask the manager."),
    ])


def downgrade() -> None:
    op.drop_table("admin_reminders")
