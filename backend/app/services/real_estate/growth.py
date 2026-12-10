"""Dated gross, invested and net lines using historical liability observations."""
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetLiability
from app.services.assets.liabilities import latest_balance
from app.services.real_estate.cost import total_invested
from app.services.real_estate.value_feed import current_value


class GrowthPoint(BaseModel):
    model_config = ConfigDict(frozen=True)

    disclaimer: str = 'Not a valuation; not for tax, loan, legal or sale purposes'

    on: date
    value: Decimal | None
    invested: Decimal
    outstanding: Decimal
    net_value: Decimal | None
    source_label: str | None


def series(db: Session, asset: Asset, dates: Iterable[date]) -> list[GrowthPoint]:
    liabilities = list(db.scalars(select(AssetLiability).where(AssetLiability.asset_id == asset.id)))
    points = []
    for on in sorted(set(dates)):
        if asset.acquired_on and on < asset.acquired_on:
            continue
        view = current_value(db, asset, on)
        debt = Decimal(0)
        for loan in liabilities:
            if (loan.start_date and on < loan.start_date) or (loan.closed_on and on >= loan.closed_on):
                continue
            balance = latest_balance(db, loan.id, on)
            debt += balance.outstanding if balance else loan.original_amount or Decimal(0)
        points.append(GrowthPoint(on=on, value=view.value, invested=total_invested(db, asset, on),
            outstanding=debt, net_value=view.value - debt if view.value is not None else None,
            source_label=view.source_label))
    return points
