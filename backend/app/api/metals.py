"""Read-only reference gold-rate history, behind the asset consent gate."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.metals import MetalRate, MetalRateAnchor, MetalRateCalibration
from app.models.user import User
from app.services.assets import flag_gate
from app.services.auth.session import get_asset_user
from app.services.metals.quality import MetalsConfig, business_days_since, clean_etfs
from app.services.metals.rate_engine import _etf_inputs, _tracking_blocked
from app.services.settings import get_setting

router = APIRouter(dependencies=[Depends(flag_gate.require_gold)])


class RatePoint(BaseModel):
    as_of: date
    price_per_g: str
    method: str
    label: str
    low_confidence: bool
    stale_business_days: int


class RatesResponse(BaseModel):
    metal: str
    purity: str
    rates: list[RatePoint]


@router.get('/metals/rates', response_model=RatesResponse)
def rates(metal: Literal['gold'] = 'gold', purity: Literal['24k','22k','18k','14k'] = '24k',
          from_: date = Query(alias='from'), to: date = Query(),
          db: Session = Depends(get_db), user: User = Depends(get_asset_user)) -> RatesResponse:
    if from_ > to:
        raise HTTPException(status_code=422, detail='from must be on or before to')
    if (to - from_).days > 400:
        raise HTTPException(status_code=422, detail='Choose a range of at most 400 days')
    rows = db.scalars(select(MetalRate).where(MetalRate.metal==metal,
        MetalRate.purity_code==purity, MetalRate.rate_date>=from_, MetalRate.rate_date<=to)
        .order_by(MetalRate.rate_date, MetalRate.method)).all()
    points = []
    for row in rows:
        cfg = MetalsConfig.from_settings(lambda key, default: get_setting(db,key,default,on=row.rate_date))
        anchor = db.scalar(select(MetalRateAnchor.anchor_date).where(MetalRateAnchor.metal==metal,
            MetalRateAnchor.kind!='rbi_statistics', MetalRateAnchor.anchor_date<=row.rate_date)
            .order_by(MetalRateAnchor.anchor_date.desc()).limit(1))
        fitted = db.scalars(select(MetalRateCalibration).where(MetalRateCalibration.as_of<=row.rate_date)
            .order_by(MetalRateCalibration.as_of.desc(),MetalRateCalibration.id.desc())).first()
        quotes, previous, backing_dates = _etf_inputs(db,row.rate_date,cfg,fitted.drift if fitted else Decimal('0'))
        clean = clean_etfs(quotes,previous,cfg=cfg)
        if clean:
            anchor = min([backing_dates[q.scheme_id] for q in clean]+([anchor] if anchor else []))
        stale = business_days_since(row.rate_date,to)
        low = row.inputs_count<cfg.min_clean_etfs or row.spread_pct>cfg.spread_alert_pct or (
            anchor is None or (row.rate_date-anchor).days>=cfg.anchor_low_confidence_days) or _tracking_blocked(fitted)
        label = 'Indicative gold price' if low else 'Unifolio gold rate · '+purity.upper()+' · derived from gold ETF NAVs'
        points.append(RatePoint(as_of=row.rate_date,price_per_g=str(row.price_per_g),method=row.method,
            label=label,low_confidence=low,stale_business_days=stale))
    return RatesResponse(metal=metal,purity=purity,rates=points)
