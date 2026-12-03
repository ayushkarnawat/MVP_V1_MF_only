"""Tax & Gains response contracts. Decimal money is serialized as strings."""
from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, PlainSerializer

from app.services.tax.estimate import money
from app.services.tax.report import AmcGain, MemberTaxPart

Money = Annotated[Decimal, PlainSerializer(lambda value: format(money(value), '.2f'), return_type=str, when_used='json')]


class TaxRates(BaseModel):
    equity_stcg: Decimal | None
    equity_ltcg: Decimal | None
    cess: Decimal | None


class TaxTiles(BaseModel):
    realised_st: Money
    realised_lt: Money
    lt_exempt: Money
    lt_taxable: Money
    estimated_tax: Money
    unrealised: Money | None
    unrealised_lt: Money | None
    unrealised_st: Money | None
    rates: TaxRates
    exemption: Money


class SlabMissingMember(BaseModel):
    member_id: UUID
    name: str


class TaxYearsOut(BaseModel):
    available_years: list[str]


class TaxGainsOut(BaseModel):
    tax_year: str
    year_label: str
    available_years: list[str]
    rule_version: str
    rule_reviewed: str | None
    parts: list[MemberTaxPart]
    realised_st: Money
    realised_lt: Money
    lt_exempt: Money
    lt_taxable: Money
    estimated_tax: Money
    unrealised: Money | None
    unrealised_lt: Money | None
    unrealised_st: Money | None
    by_amc: list[AmcGain]
    slab_missing_names: list[str]
    nav_date: date | None
    tiles: TaxTiles
    slab_missing: list[SlabMissingMember]
    has_sales: bool
    statements_to: date | None
