from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Mapping, Sequence

from sqlalchemy.orm import Session

from app.core.decimal_utils import quantize_amount
from app.services.analytics.schemas import AssetAllocationSummary
from app.services.dashboard.portfolio_insights import UNKNOWN_AMC, _pct
from app.services.dashboard.schemas import HoldingRow
from app.services.dashboard.synopsis_schemas import (
    AssetMixItemOut, AssetMixOut, CountFigure, CountFigures, FundWeightOut,
    LargestFundOut, MemberShareOut, RankedOut, SmallHoldingsOut,
)
from app.services.settings import get_setting
from app.models.reference import Scheme
from app.models.user import HouseholdMember
from app.services.analytics.asset_allocation_lookthrough import compute_asset_allocation
from app.services.analytics.lookthrough import compute_stock_holdings
from app.services.analytics.schemas import StockHoldingsSummary
from app.services.dashboard.portfolio_insights_schemas import InsightsOut, SourceGroupOut, StaleMemberOut, SynopsisOut, TopStocksOut
from app.services.freshness import MemberFreshness, member_freshness

ZERO = Decimal("0.00")
HUNDRED = Decimal("100")


@dataclass(frozen=True)
class FundAgg:
    key: str
    scheme_id: str
    fund_name: str
    amc_name: str
    value: Decimal
    member_names: dict[str, str]
    folio_ids: frozenset[str]
    as_of: date | None


def fund_key(scheme_id: str, isin_by_scheme: Mapping[str, str | None]) -> str:
    return isin_by_scheme.get(scheme_id) or f"scheme:{scheme_id}"


def _priced(row: HoldingRow) -> bool:
    return Decimal(row.units_held) > 0 and not row.nav_unavailable and row.current_value is not None


def _oldest(dates: Sequence[date | None]) -> date | None:
    return min(dates) if dates and all(d is not None for d in dates) else None


def build_funds(
    counted: Sequence[HoldingRow], values: Sequence[Decimal],
    isin_by_scheme: Mapping[str, str | None],
    *, held_members: Mapping[str, str] | None = None,
) -> list[FundAgg]:
    # PA-11 supplies household order; older callers retain first-seen member order.
    members = dict(held_members or {})
    for row in counted:
        members.setdefault(row.household_member_id, row.household_member_name)
    groups: dict[str, list[tuple[HoldingRow, Decimal]]] = {}
    for row, value in zip(counted, values, strict=True):
        if _priced(row):
            groups.setdefault(fund_key(row.scheme_id, isin_by_scheme), []).append((row, quantize_amount(value)))
    result = []
    for key, entries in groups.items():
        representative, _ = min(entries, key=lambda entry: (-entry[1], entry[0].scheme_name, entry[0].scheme_id))
        result.append(FundAgg(
            key=key, scheme_id=representative.scheme_id, fund_name=representative.scheme_name,
            amc_name=representative.amc_name.strip() or UNKNOWN_AMC,
            value=sum((value for _, value in entries), ZERO),
            member_names={member: name for member, name in members.items()
                          if any(row.household_member_id == member for row, _ in entries)},
            folio_ids=frozenset(f.folio_id for row, _ in entries for f in row.folios if Decimal(f.units) > 0),
            as_of=_oldest([row.current_nav_date for row, _ in entries]),
        ))
    return sorted(result, key=lambda fund: (-fund.value, fund.fund_name, fund.scheme_id))


def count_figures(counted: Sequence[HoldingRow], funds: Sequence[FundAgg]) -> CountFigures:
    as_of = _oldest([fund.as_of for fund in funds])
    def figure(value: int, method: str) -> CountFigure:
        return CountFigure(value=value, method=method, source="holdings", as_of=as_of)
    return CountFigures(
        unique_funds=figure(len(funds), "Distinct ISINs; scheme id when ISIN is unavailable; priced held funds only."),
        folio_count=figure(len({f.folio_id for row in counted if _priced(row) for f in row.folios if Decimal(f.units) > 0}),
                           "Distinct folios with positive units in priced held funds."),
        fund_house_count=figure(len({fund.amc_name for fund in funds}), "Distinct fund houses of priced held funds."),
        member_count=figure(len({member for fund in funds for member in fund.member_names}), "Members holding priced funds."),
    )


def top_amcs(funds: Sequence[FundAgg], total: Decimal, n: int = 3) -> list[RankedOut]:
    amounts: dict[str, Decimal] = {}
    for fund in funds:
        amounts[fund.amc_name] = amounts.get(fund.amc_name, ZERO) + fund.value
    ranked = sorted(amounts.items(), key=lambda item: (-item[1], item[0]))
    first = ranked[0][1] if ranked else ZERO
    return [RankedOut(
        name=name, value=value, pct=_pct(value, total), bar_pct=_pct(value, first),
        method="Fund-house value / priced portfolio value; bar relative to the largest fund house.",
        source="holdings", as_of=_oldest([fund.as_of for fund in funds]),
    ) for name, value in ranked[:max(0, n)]]


def _weight(fund: FundAgg, total: Decimal) -> FundWeightOut:
    return FundWeightOut(
        scheme_id=fund.scheme_id, fund_name=fund.fund_name, value=fund.value, pct=_pct(fund.value, total),
        member_names=list(fund.member_names.values()),
        method="Value grouped by ISIN / priced portfolio value.", source="holdings", as_of=fund.as_of,
    )


def largest_fund(
    funds: Sequence[FundAgg], total: Decimal, held_members: Mapping[str, str],
) -> LargestFundOut | None:
    if not funds:
        return None
    fund = min(funds, key=lambda f: (-f.value, f.fund_name, f.scheme_id))
    member_ids = [member for member in held_members if member in fund.member_names]
    member_ids.extend(sorted(set(fund.member_names) - set(member_ids)))
    return LargestFundOut(
        **(_weight(fund, total).model_dump() | {
            "member_names": [held_members.get(member, fund.member_names[member]) for member in member_ids],
        }),
        folio_count=len(fund.folio_ids), is_only_fund=len(funds) == 1,
    )


def small_holding_line(db: Session) -> Decimal:
    return get_setting(db, "overview.small_holding_pct", Decimal("2"))


def small_holdings(funds: Sequence[FundAgg], total: Decimal, line_pct: Decimal) -> SmallHoldingsOut:
    ordered = sorted(funds, key=lambda f: (-f.value, f.fund_name, f.scheme_id))
    weights = [_weight(fund, total) for fund in ordered]
    # Compare unrounded shares: rounding a 1.99999% holding must not move it above the line.
    items = [weight for weight in weights if weight.value * HUNDRED < total * line_pct] if total > 0 and len(funds) > 1 else []
    value = sum((item.value for item in items), ZERO)
    return SmallHoldingsOut(
        line_pct=line_pct.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
        items=items, weights=weights, smallest=weights[-1] if weights else None,
        total_value=value, total_pct=_pct(value, total), source="holdings",
        as_of=_oldest([fund.as_of for fund in funds]),
        method="Fund share strictly below overview.small_holding_pct; combined value / priced portfolio value.",
    )


def member_shares(
    values_by_member: Mapping[str, tuple[str, Decimal]], selected: str | None,
    *, as_of: date | None = None,
) -> list[MemberShareOut]:
    held = [(member, name, quantize_amount(value)) for member, (name, value) in values_by_member.items() if value > 0]
    total = sum((value for _, _, value in held), ZERO)
    return [MemberShareOut(
        member_id=member, name=name, value=value, pct=_pct(value, total), selected=member == selected,
        method="Member priced value / whole-household priced value.", source="holdings", as_of=as_of,
    ) for member, name, value in held]


def mix_for_band(summary: AssetAllocationSummary) -> AssetMixOut:
    amounts = {key: ZERO for key in ("equity", "debt", "gold", "others")}
    for item in summary.as_disclosed.classes:
        key = "others" if item.key == "real_estate" else "debt" if item.key == "cash_like" else item.key
        amounts[key] += item.value
    total = sum(amounts.values(), ZERO)
    basis = dict(method="As-disclosed asset allocation; real estate folded into Others; cash included in Debt.",
                 source="disclosures", as_of=summary.holdings_as_of)
    return AssetMixOut(items=[AssetMixItemOut(key=key, value=quantize_amount(value), pct=_pct(value, total), **basis)
                              for key, value in amounts.items() if value != 0], **basis)


def top_stocks_for_band(summary: StockHoldingsSummary) -> TopStocksOut | None:
    if not summary.rows and summary.non_equity_share >= HUNDRED:
        return None
    basis = dict(method="Look-through stock value / priced portfolio value; bar relative to the largest stock.",
                 source="disclosures", as_of=summary.holdings_as_of)
    first = summary.rows[0].exposure_value if summary.rows else ZERO
    unpublished = len(summary.coverage.not_published_yet)
    return TopStocksOut(
        items=[] if summary.hide_headlines else [RankedOut(
            name=row.instrument_name, value=quantize_amount(row.exposure_value),
            pct=row.exposure_pct.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
            bar_pct=_pct(row.exposure_value, first), **basis,
        ) for row in summary.rows[:3]],
        coverage_pct=summary.coverage.covered_value_pct,
        coverage_low=summary.hide_headlines or (summary.coverage.covered_value_pct < HUNDRED and unpublished > 0),
        unpublished_fund_count=unpublished, **basis,
    )


def source_groups_and_stale(
    members: Sequence[HouseholdMember], freshness: Mapping[uuid.UUID, MemberFreshness],
) -> tuple[list[SourceGroupOut], list[StaleMemberOut]]:
    groups = []
    for source in ("cas", "mfcentral"):
        covered = [member for member in members if freshness[member.id].source == source and freshness[member.id].last_date is not None]
        if covered:
            groups.append(SourceGroupOut(source=source, member_names=[member.name for member in covered],
                                          as_of=min(freshness[member.id].last_date for member in covered)))
    stale = [StaleMemberOut(member_id=str(member.id), name=member.name, days=freshness[member.id].days,
                            last_date=freshness[member.id].last_date)
             for member in members if freshness[member.id].status == "outdated"]
    return groups, stale


async def compute_synopsis(
    db: Session, *, user_id: uuid.UUID, member_id: uuid.UUID | None,
    holdings: Sequence[HoldingRow], household_holdings: Sequence[HoldingRow], insights: InsightsOut, now: datetime,
) -> SynopsisOut | None:
    members = db.query(HouseholdMember).filter_by(user_id=user_id).order_by(HouseholdMember.created_at, HouseholdMember.id).all()
    selected_members = [member for member in members if member_id is None or member.id == member_id]
    freshness = {member.id: member_freshness(db, member.id, now) for member in selected_members}
    if member_id is not None and (member_id not in freshness or freshness[member_id].status == "no_statements"):
        return None
    counted = [row for row in holdings if _priced(row)]
    if not counted:
        return None
    amounts = [quantize_amount(Decimal(row.current_value)) for row in counted]
    total = sum(amounts, ZERO)
    isins = {str(scheme_id): isin for scheme_id, isin in db.query(Scheme.id, Scheme.isin).filter(
        Scheme.id.in_({uuid.UUID(row.scheme_id) for row in counted}),
    ).all()}
    held_members = {str(member.id): member.name for member in members}
    funds = build_funds(counted, amounts, isins, held_members=held_members)
    member_values: dict[str, tuple[str, Decimal]] = {}
    for member in members:
        value = sum((quantize_amount(Decimal(row.current_value)) for row in household_holdings
                     if row.household_member_id == str(member.id) and _priced(row)), ZERO)
        member_values[str(member.id)] = (member.name, value)
    member_ids = [member.id for member in selected_members]
    allocation = await compute_asset_allocation(db, member_ids)
    stocks = await compute_stock_holdings(db, member_ids)
    sources, stale = source_groups_and_stale(selected_members, freshness)
    return SynopsisOut(
        **count_figures(counted, funds).model_dump(), top_amcs=top_amcs(funds, total), top_stocks=top_stocks_for_band(stocks),
        largest_fund=largest_fund(funds, total, held_members), asset_mix=mix_for_band(allocation),
        member_shares=member_shares(member_values, str(member_id) if member_id else None,
                                    as_of=_oldest([row.current_nav_date for row in household_holdings if _priced(row)])),
        selected_member_id=str(member_id) if member_id else None,
        small_holdings=small_holdings(funds, total, small_holding_line(db)), sources=sources, stale=stale,
        plan_split=insights.plan_split, sips=insights.sips,
    )
