"""Read funds holding a stock in each fund's latest published disclosure."""
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, ExploreFundMetrics, SchemeHolding, StockMaster
from app.services.explore import lists
from app.services.explore.fit import Percent

EQUITY = (AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL)


class StockFundRow(lists.Row):
    weight: Percent
    holdings_as_of: date


class StockFundsResult(BaseModel):
    isin: str
    stock_name: str | None
    basis: Literal["among funds with published holdings"] = "among funds with published holdings"
    plan: lists.Plan
    rows: list[StockFundRow]
    total: int
    page: int
    size: int
    as_of: date | None
    computed_at: datetime
    reason: Literal["unknown_isin", "no_published_holdings"] | None


def funds_holding(db: Session, user_id: UUID, isin: str, plan: lists.Plan = "direct", *,
                  now: datetime, scope: str = "family", page: int = 1, size: int = 25) -> StockFundsResult:
    lists._validate(plan, "name", "asc", page, size)
    isin = isin.strip().upper()
    latest = select(DisclosureBatch.scheme_id, func.max(DisclosureBatch.as_of_date).label("as_of")).where(
        DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
        DisclosureBatch.as_of_date <= lists.ist_today(now)).group_by(DisclosureBatch.scheme_id).subquery()
    weight = func.sum(SchemeHolding.pct_to_nav)
    matches = select(DisclosureBatch.scheme_id, DisclosureBatch.as_of_date.label("holdings_as_of"),
                     weight.label("weight")).select_from(SchemeHolding).join(
        DisclosureBatch, DisclosureBatch.id == SchemeHolding.batch_id).join(latest, and_(
            DisclosureBatch.scheme_id == latest.c.scheme_id, DisclosureBatch.as_of_date == latest.c.as_of)).join(
        ExploreFundMetrics, ExploreFundMetrics.scheme_id == DisclosureBatch.scheme_id).where(
            DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
            SchemeHolding.isin == isin, SchemeHolding.asset_type.in_(EQUITY),
            *lists._visible(plan), or_(ExploreFundMetrics.option_kind.is_(None),
                ExploreFundMetrics.option_kind.not_in(("idcw_payout", "idcw_reinvest", "bonus")))).group_by(
        DisclosureBatch.scheme_id, DisclosureBatch.as_of_date).having(weight > 0).subquery()
    total, as_of = db.execute(select(func.count(), func.max(matches.c.holdings_as_of)).select_from(matches)).one()
    ordered = select(matches).order_by(matches.c.weight.desc(), matches.c.scheme_id)
    page_rows = db.execute(ordered.offset((page - 1) * size).limit(size)).all()
    stored = {row.scheme_id: lists.StoredRow.model_validate(row) for row in db.scalars(
        select(ExploreFundMetrics).where(ExploreFundMetrics.scheme_id.in_([r.scheme_id for r in page_rows])))}
    decorated = lists._decorate(db, user_id, [stored[r.scheme_id] for r in page_rows], now, "category", scope)
    rows = [StockFundRow(**row.model_dump(exclude={"rank", "score"}), rank=None, score=None,
                         weight=holding.weight, holdings_as_of=holding.holdings_as_of)
            for row, holding in zip(decorated, page_rows)]
    stock_name = db.scalar(select(StockMaster.name).where(StockMaster.isin == isin))
    known = stock_name is not None
    if not known:
        fallback = select(SchemeHolding.instrument_name).where(SchemeHolding.isin == isin)
        if total:
            fallback = fallback.join(DisclosureBatch, DisclosureBatch.id == SchemeHolding.batch_id).join(
                matches, and_(DisclosureBatch.scheme_id == matches.c.scheme_id,
                              DisclosureBatch.as_of_date == matches.c.holdings_as_of)).where(
                                  SchemeHolding.asset_type.in_(EQUITY))
        stock_name = db.scalar(fallback.order_by(SchemeHolding.pct_to_nav.desc(), SchemeHolding.id).limit(1))
        known = stock_name is not None
    return StockFundsResult(isin=isin, stock_name=stock_name, plan=plan, rows=rows, total=total,
                            page=page, size=size, as_of=as_of, computed_at=now,
                            reason=None if total else "no_published_holdings" if known else "unknown_isin")
