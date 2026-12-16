"""Tax & Gains response contracts. Decimal money is serialized as strings."""
from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer
from app.services.tax.availability import UnavailableFund

from app.services.tax.estimate import money
from app.services.tax.report import AmcGain, MemberTaxPart

Money = Annotated[Decimal, PlainSerializer(lambda value: format(money(value), '.2f'), return_type=str, when_used='json')]


class TaxRates(BaseModel):
    equity_stcg: Decimal | None
    equity_ltcg: Decimal | None
    cess: Decimal | None


class TaxTiles(BaseModel):
    realised_st: Money | None
    realised_lt: Money | None
    lt_exempt: Money | None
    lt_taxable: Money | None
    estimated_tax: Money | None
    unrealised: Money | None
    unrealised_lt: Money | None
    unrealised_st: Money | None
    rates: TaxRates
    exemption: Money


class SlabMissingMember(BaseModel):
    member_id: UUID
    name: str


class NotIncludedOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    member_id: UUID
    member_name: str
    scheme_id: UUID
    fund: str
    kind: str
    reason: str
    text: str
    units: Decimal
    value: Money | None
    lots: int


class TaxYearsOut(BaseModel):
    available_years: list[str]


class TaxGainsOut(BaseModel):
    tax_year: str
    year_label: str
    available_years: list[str]
    rule_version: str
    rule_reviewed: str | None
    parts: list[MemberTaxPart]
    realised_st: Money | None
    realised_lt: Money | None
    lt_exempt: Money | None
    lt_taxable: Money | None
    estimated_tax: Money | None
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
    unavailable_funds: list[UnavailableFund] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    # Tax D4: totals cover what can be worked out; not_included lists the rest.
    partial: bool = False
    realised_partial: bool = False
    unrealised_partial: bool = False
    not_included: list[NotIncludedOut] = Field(default_factory=list)
    # Tax D3: False when the rules used were changed by the Owner after the CA review.
    rules_ca_reviewed: bool = True
