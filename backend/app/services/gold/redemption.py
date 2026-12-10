"""On-demand SGB proposals. Notification state belongs to the reminder service."""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import AssetCashFlow
from app.models.metals import MetalRateAnchor, SgbSeries
from app.services.assets.cash_flows import FlowIn
from app.services.gold.sale import active_gold, dispose, remaining_lots


@dataclass(frozen=True)
class RedemptionProposal:
    holding_id: UUID
    series_id: UUID
    redemption_date: date
    amount: Decimal
    proposed_on: date
    premature: bool = False

    @property
    def default_confirmed_after(self) -> date:
        return self.proposed_on + timedelta(days=30)

    def default_confirmed_on(self, on: date) -> bool:
        return not self.premature and on >= self.default_confirmed_after


def propose(db: Session, holding_id: UUID, *, proposed_on: date,
            premature: bool = False) -> RedemptionProposal | None:
    _, detail = active_gold(db, holding_id)
    if detail.gold_type != 'sgb' or detail.sgb_series_id is None:
        raise ValueError('An SGB series is required')
    series = db.get(SgbSeries, detail.sgb_series_id)
    if series is None:
        raise ValueError('SGB series not found')
    earliest = series.first_premature_date if premature else series.maturity_date
    kind = 'sgb_premature_redemption' if premature else 'sgb_final_redemption'
    anchor = db.scalar(select(MetalRateAnchor).where(
        MetalRateAnchor.sgb_series_id == series.id, MetalRateAnchor.metal == 'gold',
        MetalRateAnchor.kind == kind, MetalRateAnchor.anchor_date >= earliest,
        MetalRateAnchor.anchor_date <= proposed_on).order_by(
            MetalRateAnchor.anchor_date.desc(), MetalRateAnchor.price_per_g_999.desc()).limit(1))
    if anchor is None:
        return None
    grams = sum((lot.quantity for lot in remaining_lots(db, holding_id, anchor.anchor_date)), Decimal('0'))
    if grams <= 0:
        return None
    return RedemptionProposal(holding_id, series.id, anchor.anchor_date,
                              (grams * anchor.price_per_g_999).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP), proposed_on, premature)


def confirm(db: Session, proposal: RedemptionProposal, held: bool, on: date) -> AssetCashFlow | None:
    if not held:
        return None
    if on < proposal.proposed_on or on < proposal.redemption_date:
        raise ValueError('Confirmation cannot precede the proposal')
    current = propose(db, proposal.holding_id, proposed_on=proposal.proposed_on,
                      premature=proposal.premature)
    if current != proposal:
        raise ValueError('Redemption proposal has changed')
    grams = sum((lot.quantity for lot in remaining_lots(db, proposal.holding_id,
                                                       proposal.redemption_date)), Decimal('0'))
    result = dispose(db, proposal.holding_id, FlowIn(flow_date=proposal.redemption_date,
                     kind='redemption', source='rbi_notice', quantity=grams, amount=proposal.amount))
    return result.flow
