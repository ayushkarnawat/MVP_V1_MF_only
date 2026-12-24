from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Sequence

from app.core.decimal_utils import quantize_amount
from app.services.dashboard.portfolio_schemas import zero_unsigned
from app.services.dashboard.schemas import HoldingRow, RealizedSummary, XirrBasis, XirrCaution, XirrDisclaimerOut
from app.services.dashboard.xirr import DashboardXirrSummary
from app.services.home.movers import Movers
from app.services.dashboard.schemas import NotCountedFund, not_counted_funds


PCT = Decimal("0.0001")


@dataclass(frozen=True)
class PortfolioSummary:
    total_value: Decimal
    total_invested: Decimal
    unrealized_gain: Decimal
    unrealized_pct: Decimal | None
    realized_gain: Decimal
    today_gain: Decimal
    today_pct: Decimal | None
    previous_nav_date: date | None
    lifetime_xirr: str | None
    current_holdings_xirr: str | None
    lifetime_xirr_disclaimer: XirrDisclaimerOut | None
    current_holdings_xirr_disclaimer: XirrDisclaimerOut | None
    xirr_as_of: str | None = None
    lifetime_xirr_basis: XirrBasis | None = None
    current_holdings_xirr_basis: XirrBasis | None = None
    lifetime_since_purchase: str | None = None
    current_holdings_since_purchase: str | None = None
    lifetime_xirr_caution: XirrCaution | None = None
    current_holdings_xirr_caution: XirrCaution | None = None
    not_counted: list[NotCountedFund] = field(default_factory=list)
    has_opening_lot: bool = False


def holdings_total(holdings: Sequence[HoldingRow]) -> Decimal:
    return sum(
        (quantize_amount(Decimal(row.current_value)) for row in holdings
         if not row.nav_unavailable and row.current_value is not None), Decimal("0.00")
    )


def compute_portfolio_summary(
    holdings: Sequence[HoldingRow],
    xirr_summary: DashboardXirrSummary,
    realized_summary: RealizedSummary,
    movers: Movers,
) -> PortfolioSummary:
    valued = [
        row for row in holdings if not row.nav_unavailable and row.current_value is not None
    ]
    total_value = holdings_total(holdings)
    total_invested = sum(
        (quantize_amount(Decimal(row.amount_invested)) for row in valued), Decimal("0.00")
    )
    unrealized_gain = zero_unsigned(total_value - total_invested)
    unrealized_pct = (
        zero_unsigned((unrealized_gain / total_invested * Decimal("100")).quantize(PCT))
        if total_invested != 0 else None
    )
    return PortfolioSummary(
        has_opening_lot=xirr_summary.has_opening_lot or any(row.opening_lot is not None for row in valued),
        not_counted=not_counted_funds(holdings),
        total_value=total_value,
        total_invested=total_invested,
        unrealized_gain=unrealized_gain,
        unrealized_pct=unrealized_pct,
        realized_gain=zero_unsigned(quantize_amount(Decimal(realized_summary.total))),
        today_gain=zero_unsigned(movers.net_change),
        today_pct=None if movers.net_pct is None else zero_unsigned(movers.net_pct),
        previous_nav_date=movers.previous_nav_date,
        lifetime_xirr=xirr_summary.lifetime_xirr,
        current_holdings_xirr=xirr_summary.current_holdings_xirr,
        xirr_as_of=xirr_summary.as_of.isoformat() if xirr_summary.as_of else None,
        lifetime_xirr_basis=xirr_summary.lifetime_xirr_basis,
        current_holdings_xirr_basis=xirr_summary.current_holdings_xirr_basis,
        lifetime_since_purchase=xirr_summary.lifetime_since_purchase,
        current_holdings_since_purchase=xirr_summary.current_holdings_since_purchase,
        lifetime_xirr_caution=xirr_summary.lifetime_xirr_caution,
        current_holdings_xirr_caution=xirr_summary.current_holdings_xirr_caution,
        lifetime_xirr_disclaimer=(
            xirr_summary.lifetime_xirr_disclaimer.to_schema()
            if xirr_summary.lifetime_xirr_disclaimer else None
        ),
        current_holdings_xirr_disclaimer=(
            xirr_summary.current_holdings_xirr_disclaimer.to_schema()
            if xirr_summary.current_holdings_xirr_disclaimer else None
        ),
    )
