"""Capital invested, excluding recurring income and operating expenses."""
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetCashFlow


def total_invested(db: Session, asset: Asset, on: date) -> Decimal:
    flows = db.scalars(select(AssetCashFlow).where(
        AssetCashFlow.asset_id == asset.id, AssetCashFlow.flow_date <= on,
        AssetCashFlow.kind.in_(['purchase', 'capital_cost'])))
    return sum((flow.amount + (flow.charges or Decimal(0)) for flow in flows), Decimal(0))
