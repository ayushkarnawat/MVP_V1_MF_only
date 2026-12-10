from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.real_estate_ref import PinDirectory


class PinOffice(BaseModel):
    office_name: str
    office_type: str


class PinSource(BaseModel):
    name: str = "India Post via data.gov.in"
    url: str = "https://www.data.gov.in/"
    attribution: str = "Contains India Post PIN directory information from data.gov.in, licensed under GODL-India."


class PinInfo(BaseModel):
    offices: list[PinOffice]
    district: str
    state_code: str
    index_geo_code: str | None = None
    sources: list[PinSource] = []


def lookup(db: Session, pin: str) -> PinInfo | None:
    rows = list(db.scalars(select(PinDirectory).where(PinDirectory.pin == pin).order_by(PinDirectory.office_name)))
    if not rows:
        return None
    row = rows[0]
    return PinInfo(
        offices=[PinOffice(office_name=item.office_name, office_type=item.office_type) for item in rows],
        district=row.district, state_code=row.state_code, index_geo_code=row.index_geo_code,
        sources=[PinSource()],
    )
