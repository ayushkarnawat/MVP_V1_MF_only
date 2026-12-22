"""Seven one-off AMC data checks for the operations team."""
from datetime import date

from alembic import op
import sqlalchemy as sa

revision = "0101"
down_revision = "0100"
branch_labels = None
depends_on = None

_MESSAGES = {
    "2026-12-31": """Is the November catch-up finished?
Today is the last day SBI and LIC can load November automatically.
1. Admin, Jobs: the holdings job was started after the fixes went live, and it finished.
2. SBI shows November holdings. LIC shows both of its files.
3. Bajaj, Angel One, Trust and WhiteOak have November holdings.
If not: these files can still be loaded by hand until 14 January.
""",
    "2027-01-08": """The factsheet window opens
1. Admin, Jobs: the factsheet job ran this morning.
2. No fund house was marked done with a November factsheet.
If a November factsheet was saved as the new month, stop the job and tell Claude.
""",
    "2027-01-11": """Have the December holdings arrived?
1. Admin, Today: each late house has its own alert with its name and the reason.
2. The alert email reached all three people.
3. Most automatic houses show 31 December.
4. Start the by-hand round for the houses on the list.
""",
    "2027-01-14": """Finish the by-hand round
Last day for late November files.
1. Every by-hand house shows 31 December, or has a reason.
2. The number of schemes per house is close to last month.
3. No file from the wrong month was saved.
""",
    "2027-01-20": """Accuracy check of 20 funds
1. Pick 20 funds: 10 our users hold, and 10 from different houses.
2. For each, compare the top five holdings, the as-on date and the fund manager with the fund house's own file.
3. All 20 must match.
4. Home: Others is not large for a member who holds only equity funds.
Fund scores are calculated on 22 January from this data, so fix mistakes before then.
""",
    "2027-01-27": """January sign-off
Both windows closed on 25 January.
1. Holdings: at least 51 of 52 houses on 31 December.
2. Factsheets: every house we can read is on December.
3. Every missing house has an alert that names it.
4. Expense ratios and gold rates have no unexplained gaps.
5. Note what still needed a person, and decide what February should improve.
""",
    "2027-02-02": """The 31 January weekend rule
31 January is a Sunday.
1. Houses with a file dated 31 January use that file only.
2. Houses that publish only 29 January are accepted.
3. No house has two files saved for the same month.
""",
}


def _reminders() -> sa.TableClause:
    return sa.table("admin_reminders", sa.column("key", sa.Text()), sa.column("message", sa.Text()),
                    sa.column("earliest_date", sa.Date()), sa.column("condition_key", sa.Text()),
                    sa.column("recipient", sa.Text()))


def upgrade() -> None:
    op.bulk_insert(_reminders(), [
        dict(key=f"amc-{day}", message=message, earliest_date=date.fromisoformat(day),
             condition_key="always", recipient="team")
        for day, message in _MESSAGES.items()
    ])


def downgrade() -> None:
    reminders = _reminders()
    op.execute(reminders.delete().where(reminders.c.key.in_([f"amc-{day}" for day in _MESSAGES])))
