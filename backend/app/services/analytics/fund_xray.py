"""Selection of the largest equity-oriented funds in a member scope."""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
import uuid

from sqlalchemy.orm import Session

from app.services.analytics.equity_universe import is_equity_fund, net_domestic_equity_pct
from app.services.analytics.lookthrough import scheme_values
from app.services.dashboard.holdings import compute_holdings
from app.services.home.allocation import bucket_class


@dataclass(frozen=True)
class XrayScheme:
    scheme_id: uuid.UUID
    name: str
    amc_name: str
    sebi_category: str
    net_domestic_equity_pct: Decimal | None
    value: Decimal

    @property
    def is_debt(self) -> bool:
        return bucket_class(self.sebi_category) == "debt"


def is_equity_oriented(scheme: XrayScheme) -> bool:
    return is_equity_fund(scheme.sebi_category, scheme.net_domestic_equity_pct)


@dataclass(frozen=True)
class TopThree:
    funds: tuple[XrayScheme, ...]
    skipped_debt: XrayScheme | None
    scope_total: Decimal
    scope_schemes: int


def pick_top_three(schemes: Sequence[XrayScheme]) -> TopThree:
    valued = sorted((s for s in schemes if s.value > 0),
                    key=lambda s: (-s.value, s.name, s.scheme_id))
    equity = {s.scheme_id: is_equity_oriented(s) for s in valued}
    funds = tuple(s for s in valued if equity[s.scheme_id])[:3]
    skipped = next((s for s in valued if not equity[s.scheme_id] and s.is_debt
                    and (len(funds) < 3 or s.value > funds[2].value)), None)
    return TopThree(funds, skipped, sum((s.value for s in valued), Decimal("0")), len(valued))


async def schemes_in_scope(db: Session, member_ids: Sequence[uuid.UUID]) -> list[XrayScheme]:
    holdings = await compute_holdings(db, list(member_ids))
    values, _, missing = scheme_values(holdings)
    unvalued = set(missing)
    metadata = {uuid.UUID(row.scheme_id): row for row in holdings}
    return [XrayScheme(scheme_id, metadata[scheme_id].scheme_name, metadata[scheme_id].amc_name,
                       metadata[scheme_id].sebi_category or "", net_domestic_equity_pct(db, scheme_id), value)
            for scheme_id, value in values.items() if value > 0 and scheme_id not in unvalued]
