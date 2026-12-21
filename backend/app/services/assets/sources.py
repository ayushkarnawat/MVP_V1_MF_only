"""Public provenance and refresh cadence for asset estimates."""
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.metals import MetalRateAnchor, SgbSeries
from app.models.price_index import PriceIndexSeries
from app.models.real_estate_ref import PinDirectory, RrRate
from app.models.reference import NavHistory


class DataSourceOut(BaseModel):
    key: str
    name: str
    used_for: str
    update_cadence: str
    attribution: str | None = None
    status: Literal['loaded', 'not_loaded'] = 'not_loaded'


def data_sources(db: Session | None = None) -> list[DataSourceOut]:
    rows = [
        DataSourceOut(key="amfi", name="AMFI", used_for="Mutual fund NAVs used in gold estimates",
                      update_cadence="Daily"),
        DataSourceOut(key="rbi", name="RBI", used_for="Sovereign Gold Bond notices and gold price anchors",
                      update_cadence="Weekly notice checks"),
        DataSourceOut(key="nhb", name="NHB RESIDEX", used_for="City house price indices",
                      update_cadence="Quarterly"),
        DataSourceOut(key="india_post", name="India Post", used_for="PIN directory",
                      update_cadence="Monthly",
                      attribution="Source: Department of Posts, Government of India, via data.gov.in. Licensed under the Government Open Data License - India (GODL-India)."),
        DataSourceOut(key="maharashtra", name="Maharashtra", used_for="Ready Reckoner reference rates",
                      update_cadence="User-entered rate from the official lookup"),
        DataSourceOut(key="delhi", name="Delhi", used_for="Circle rate reference table",
                      update_cadence="Annual review of the manually entered table"),
    ]
    if db is not None:
        queries = {
            'amfi': select(NavHistory.scheme_id).limit(1),
            'rbi': select(MetalRateAnchor.anchor_date).where(MetalRateAnchor.metal == 'gold').limit(1),
            'nhb': select(PriceIndexSeries.index_code).where(PriceIndexSeries.index_code.in_(
                ('NHB_BY2018_ASSESS', 'NHB_BY2024_ASSESS'))).limit(1),
            'india_post': select(PinDirectory.pin).limit(1),
            'maharashtra': select(RrRate.id).where(RrRate.state_code == 'MH').limit(1),
            'delhi': select(RrRate.id).where(RrRate.state_code == 'DL').limit(1),
        }
        for row in rows:
            loaded = db.scalar(queries[row.key]) is not None
            if row.key == 'rbi' and not loaded:
                loaded = db.scalar(select(SgbSeries.id).limit(1)) is not None
            row.status = 'loaded' if loaded else 'not_loaded'
    return rows
