"""What-if inputs and staged responses. Money leaves the service as strings."""
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.tax.whatif_copy import BlockedReason
from app.services.tax.availability import UnavailableFund


class InputModel(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

    @field_validator('*', mode='before')
    @classmethod
    def no_floats(cls, value):
        if isinstance(value, (float, bool)):
            raise ValueError('Use decimal strings for numbers')
        return value


class SellIn(InputModel):
    scheme_id: UUID
    folio_id: UUID | None = None
    by: Literal['amount', 'units', 'pct']
    value: Decimal


class BuyIn(InputModel):
    scheme_id: UUID
    pct: Decimal


class ExitLoadIn(InputModel):
    scheme_id: UUID
    pct: Decimal = Field(ge=0, le=100)
    days: int = Field(ge=0)


class Overrides(InputModel):
    exit_loads: list[ExitLoadIn] = Field(default_factory=list)
    no_exit_load: list[UUID] = Field(default_factory=list)
    exemption_used: Decimal | None = Field(default=None, ge=0)


class WhatIfRequest(InputModel):
    member_id: UUID | None = None
    sells: list[SellIn] = Field(min_length=1)
    buys: list[BuyIn] = Field(default_factory=list)
    keep_cagr: Decimal | None = None
    switch_cagr: Decimal | None = None
    horizon_years: int = 10
    overrides: Overrides = Field(default_factory=Overrides)
    sale_date: date | None = None


class LotOut(BaseModel):
    folio_id: UUID
    purchase_date: date
    units: str
    cost: str
    cost_for_tax: str
    grandfathered_cost: str | None
    value: str
    gain: str | None
    long_term: bool
    load: str | None
    load_ends_in: int | None
    becomes_long_in: int | None


class SellBlock(BaseModel):
    scheme_id: UUID
    scheme_name: str
    holding_value: str
    folios: int
    lots: list[LotOut]
    facts: list[str]
    nav_date: date | None = None
    nav: str | None = None


class BlockedOut(BaseModel):
    scheme_id: UUID
    folio_id: UUID
    units: str
    value: str
    reason: BlockedReason
    until: date | None
    fix: str | None
    text: str


class NeedsInput(BaseModel):
    kind: Literal['exit_load'] = 'exit_load'
    scheme_id: UUID
    scheme_name: str


class Withheld(BaseModel):
    reason: Literal['slab_missing', 'exit_load_unknown', 'tax_rule_missing', 'recent_price_missing',
                    'exemption_unknown', 'history_incomplete']
    text: str


class CostLines(BaseModel):
    sale_value: str
    exit_load: str
    stt: str
    long_tax: str | None = None
    short_tax: str | None = None
    slab_tax: str | None = None
    surcharge: str | None = None
    cess: str | None = None
    tax_total: str | None = None
    stamp_duty: str | None = None
    reinvestable: str | None = None
    total_costs: str | None = None
    total_costs_pct: str | None = None
    rules: dict[str, str] = Field(default_factory=dict)


class SettingsUsed(BaseModel):
    exemption_used: str | None
    exemption_source: Literal['tax_and_gains', 'edited', 'unknown']
    income_band_text: str
    rates_as_on: date
    rule_version: str


class BuyAmount(BaseModel):
    scheme_id: UUID
    scheme_name: str
    pct: str
    amount: str


class CompareRow(BaseModel):
    label: str
    keep: str
    switch: str
    difference: str


class CompareResult(BaseModel):
    rows: list[CompareRow]
    break_even_pct: str | None
    break_even_exact: str | None
    equal_returns_keep_ahead_by: str | None
    difference_per_year_pct: str
    grid: list[list[str]]
    grid_keep_axis: list[str]
    grid_switch_axis: list[str]
    projection: list[str]


class WhatIfResult(BaseModel):
    stage: Literal['lots', 'costs', 'compare']
    lots: list[SellBlock]
    blocked: list[BlockedOut]
    needs_input: list[NeedsInput]
    withheld: Withheld | None = None
    costs: CostLines | None = None
    settings_used: SettingsUsed
    buy_amounts: list[BuyAmount] = Field(default_factory=list)
    result: CompareResult | None = None
    facts: list[str] = Field(default_factory=list)
    disclaimer: str
    standard_line: str
    unavailable_funds: list[UnavailableFund] = Field(default_factory=list)
    surcharge_notice: str | None = None
    warnings: list[str] = Field(default_factory=list)
