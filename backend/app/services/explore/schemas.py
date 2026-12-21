"""Typed search groups; prices are stored NAVs rendered as decimal strings."""
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.services.explore.normalise import OptionKind


class SearchModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FundRow(SearchModel):
    scheme_id: UUID
    name: str
    amc_name: str
    category: str
    plan: Literal["direct", "regular"] | None = None
    option: OptionKind | None = None
    held: bool = False
    nav: str | None = None
    nav_date: date | None = None
    data_flags: list[str] = Field(default_factory=list)


class NameGroup(SearchModel):
    name: str
    fund_count: int


class StockGroup(NameGroup):
    isin: str


class SearchResult(SearchModel):
    your_funds: list[FundRow] = Field(default_factory=list)
    all_funds: list[FundRow] = Field(default_factory=list)
    fund_houses: list[NameGroup] = Field(default_factory=list)
    managers: list[NameGroup] = Field(default_factory=list)
    stocks: list[StockGroup] = Field(default_factory=list)
    total_matches: int = 0
    hint: Literal["type_more"] | None = None
    as_of: date | None = None
    computed_at: datetime
