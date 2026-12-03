"""Owner-approved explanations for incomplete tax and price inputs."""
from dataclasses import dataclass
from uuid import UUID

TAX_UNAVAILABLE = "We can't work out tax for this fund yet."
SURCHARGE_NOT_INCLUDED = 'Surcharge is not included.'
RECENT_PRICE_MISSING = "We don't have a recent price for this fund."


@dataclass(frozen=True)
class UnavailableFund:
    scheme_id: UUID
    scheme_name: str
    text: str = TAX_UNAVAILABLE
    member_id: UUID | None = None
