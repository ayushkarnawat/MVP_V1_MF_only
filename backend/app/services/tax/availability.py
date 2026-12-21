"""Owner-approved explanations for incomplete tax and price inputs."""
from dataclasses import dataclass
from uuid import UUID

from app.services.tax.whatif_copy import BLOCKED_TEXT

TAX_UNAVAILABLE = "We can't work out tax for this fund yet."
SURCHARGE_NOT_INCLUDED = 'Surcharge is not included.'
RECENT_PRICE_MISSING = "We don't have a recent price for this fund."

# Tax D4: why a sale or holding is left out of the totals. The first three reuse approved
# wording; 'unknown_date' is new copy (plain words, owner may replace it).
NOT_INCLUDED_TEXT = {
    'tax_rule_missing': TAX_UNAVAILABLE,
    'nav_2018_missing': BLOCKED_TEXT['nav_2018_missing'],
    'price_missing': RECENT_PRICE_MISSING,
    'unknown_date': 'The purchase date or cost of these units is not known.',
}
# Tax D4 label for totals that leave something out. New copy; the owner may replace the wording.
PARTIAL_TOTALS_TEXT = ("Partial totals: the sales and holdings listed under 'Not included' are left out "
                       "because we can't work them out yet.")
NOT_INCLUDED_TITLE = 'Not included'


@dataclass(frozen=True)
class UnavailableFund:
    scheme_id: UUID
    scheme_name: str
    text: str = TAX_UNAVAILABLE
    member_id: UUID | None = None
