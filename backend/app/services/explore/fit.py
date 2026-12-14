"""Portfolio fit reads stored Analytics and disclosures; it never recomputes them."""
from __future__ import annotations

import hashlib
from collections import defaultdict
from collections.abc import Iterable
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Annotated, Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field, PlainSerializer, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion
from app.models.analytics import AnalyticsSection
from app.models.enums import AssetType, ConsentAction, ConsentDocumentType, ConsentPurpose, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding, StockMaster
from app.models.user import HouseholdMember
from app.services.admin import content
from app.services.explore.held import held_scheme_ids
from app.services.legal.consent import latest_state

KEY = "explore_portfolio_fit"
CONSENT_TEXT = "**See how this fund fits what you already own.**\nTo show this, Unifolio compares this fund's stocks with the funds in your uploaded statements. It uses only data already in your account. Nothing is shared with the fund house or anyone else. You can turn this off at any time in Profile.\n[Show me]  [Not now]"
_ZERO = Decimal("0")
_EQUITY = (AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL)
Scope = Literal["family"] | UUID
Caveat = Literal["disclosure_may_be_weeks_old", "overlap_not_good_or_bad", "portfolio_list_truncated"]


def _percent(value: Decimal) -> str:
    rounded = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return format(abs(rounded) if rounded == 0 else rounded, "f")


Percent = Annotated[Decimal, PlainSerializer(_percent, return_type=str, when_used="json")]


class HeldVia(BaseModel):
    scheme_id: UUID
    scheme_name: str


class PortfolioStock(BaseModel):
    isin: str | None = None
    instrument_name: str
    exposure_pct: Decimal
    contributing_funds: list[HeldVia] = Field(default_factory=list)


class StoredPortfolio(BaseModel):
    rows: list[PortfolioStock]
    holdings_as_of: date | None
    total_portfolio_value: Decimal
    truncated: bool = False
    total_stock_count: int


class SharedStock(BaseModel):
    isin: str
    name: str
    weight_in_fund: Percent
    weight_in_portfolio: Percent
    shared: Percent
    held_via: list[HeldVia]


class FitResult(BaseModel):
    overlap_pct: Percent
    basis: str
    shared_stocks: list[SharedStock]
    as_of: date
    computed_at: datetime
    caveats: list[Caveat]
    partial: bool = False
    portfolio_stocks_counted: int = 0
    portfolio_stocks_total: int = 0


class Unavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["consent_required", "no_portfolio", "no_lookthrough", "no_disclosure"]
    as_of: date | None = None
    computed_at: datetime


def seed_fit_consent(db: Session, *, now: datetime | None = None) -> None:
    """Register the approved copy as an Admin draft; Admin owns publication."""
    if db.scalar(select(ContentVersion.id).where(ContentVersion.kind == "consent", ContentVersion.key == KEY).limit(1)):
        return
    creator = db.scalar(select(AdminUser.id).where(AdminUser.role == "owner", AdminUser.status.in_(("active", "invited")))
                        .order_by(AdminUser.created_at, AdminUser.id).limit(1))
    if creator is None:
        return
    when = now or datetime.now(timezone.utc)
    content._insert(db, None, created_by=creator, kind="consent", key=KEY,
                    body={"text": CONSENT_TEXT}, effective_from=when.date(),
                    reason="Seed Explore fit consent approved on 7 Dec 2026", needs_legal_ok=True)


def _consented(db: Session, user_id: UUID, on: date) -> bool:
    doc = content.current(db, "consent", KEY, on=on)
    if doc is None or not isinstance(doc.body, dict) or not isinstance(doc.body.get("text"), str) or not doc.body["text"].strip():
        return False
    record = latest_state(db, user_id).get(ConsentPurpose.EXPLORE_PORTFOLIO_FIT)
    return bool(record is not None and record.action == ConsentAction.GIVEN
                and record.document_type == ConsentDocumentType.EXPLORE_PORTFOLIO_FIT
                and record.document_version == str(doc.version)
                and record.document_sha256 == hashlib.sha256(doc.body["text"].encode()).hexdigest())


def overlap_rows(candidate: Iterable[tuple[str, str, Decimal]],
                 portfolio: Iterable[PortfolioStock | dict]) -> list[SharedStock]:
    candidate_weights: dict[str, Decimal] = defaultdict(lambda: _ZERO)
    names: dict[str, str] = {}
    for isin, name, weight in candidate:
        if weight > _ZERO:
            candidate_weights[isin] += weight
            names.setdefault(isin, name)
    exposure: dict[str, Decimal] = defaultdict(lambda: _ZERO)
    via: dict[str, dict[UUID, HeldVia]] = defaultdict(dict)
    for value in portfolio:
        row = value if isinstance(value, PortfolioStock) else PortfolioStock.model_validate(value)
        if not row.isin or row.exposure_pct <= _ZERO:
            continue
        exposure[row.isin] += row.exposure_pct
        for fund in row.contributing_funds:
            via[row.isin][fund.scheme_id] = fund
    result = [SharedStock(isin=isin, name=names[isin], weight_in_fund=weight,
                          weight_in_portfolio=exposure[isin], shared=min(weight, exposure[isin]),
                          held_via=sorted(via[isin].values(), key=lambda fund: (fund.scheme_name, str(fund.scheme_id))))
              for isin, weight in candidate_weights.items() if exposure[isin] > _ZERO]
    return sorted(result, key=lambda row: (-row.shared, row.isin))


def portfolio_fit(db: Session, user_id: UUID, scheme_id: UUID, scope: Scope | str,
                  *, now: datetime | None = None) -> FitResult | Unavailable:
    when = now or datetime.now(timezone.utc)
    if db.get(Scheme, scheme_id) is None:
        raise HTTPException(404, "Scheme not found.")
    scope_key = "combined"
    if scope != "family":
        try:
            member_id = UUID(str(scope))
        except ValueError:
            raise HTTPException(400, 'scope must be "family" or a household member id.') from None
        member = db.get(HouseholdMember, member_id)
        if member is None or member.user_id != user_id:
            raise HTTPException(404, "Household member not found.")
        scope_key = str(member_id)
    if not _consented(db, user_id, when.date()):
        return Unavailable(reason="consent_required", computed_at=when)
    if not held_scheme_ids(db, user_id):
        return Unavailable(reason="no_portfolio", computed_at=when)
    section = db.get(AnalyticsSection, (user_id, scope_key, "stock_holdings"))
    if section is None:
        return Unavailable(reason="no_lookthrough", computed_at=when)
    payload = section.payload.get("stock_holdings") if scope_key == "combined" else section.payload
    try:
        stored = StoredPortfolio.model_validate(payload)
    except ValidationError:
        return Unavailable(reason="no_lookthrough", computed_at=when)
    if stored.total_portfolio_value <= _ZERO:
        return Unavailable(reason="no_portfolio", computed_at=when)
    if stored.holdings_as_of is None:
        return Unavailable(reason="no_lookthrough", computed_at=when)
    batch = db.scalar(select(DisclosureBatch).where(DisclosureBatch.scheme_id == scheme_id,
        DisclosureBatch.status == DisclosureBatchStatus.WRITTEN, DisclosureBatch.as_of_date <= when.date())
        .order_by(DisclosureBatch.as_of_date.desc(), DisclosureBatch.written_at.desc(), DisclosureBatch.id).limit(1))
    if batch is None:
        return Unavailable(reason="no_disclosure", computed_at=when)
    candidate = db.execute(select(SchemeHolding.isin, SchemeHolding.instrument_name, SchemeHolding.pct_to_nav)
        .where(SchemeHolding.batch_id == batch.id, SchemeHolding.isin.is_not(None), SchemeHolding.asset_type.in_(_EQUITY)))
    # Older stored rows can lack ISIN. Resolve only an unambiguous exact name.
    missing_names = {row.instrument_name.casefold() for row in stored.rows if not row.isin}
    if missing_names:
        matches: dict[str, list[str]] = defaultdict(list)
        for isin, name in db.execute(select(StockMaster.isin, StockMaster.name).where(func.lower(StockMaster.name).in_(missing_names))):
            matches[name.casefold()].append(isin)
        for row in stored.rows:
            isins = matches.get(row.instrument_name.casefold(), [])
            if not row.isin and len(isins) == 1:
                row.isin = isins[0]
    shared = overlap_rows(candidate, stored.rows)
    as_of = min(batch.as_of_date, stored.holdings_as_of)
    caveats: list[Caveat] = ["disclosure_may_be_weeks_old", "overlap_not_good_or_bad"]
    if stored.truncated:
        caveats.append("portfolio_list_truncated")
    return FitResult(overlap_pct=sum((row.shared for row in shared), _ZERO),
        basis=f"look-through, as of {as_of.isoformat()}", shared_stocks=shared,
        as_of=as_of, computed_at=when, caveats=caveats, partial=stored.truncated,
        portfolio_stocks_counted=len(stored.rows), portfolio_stocks_total=stored.total_stock_count)
