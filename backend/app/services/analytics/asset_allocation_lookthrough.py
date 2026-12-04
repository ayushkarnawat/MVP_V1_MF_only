"""Attribute 13: raw disclosure classes, normalized to included exposure."""
import uuid
from dataclasses import replace
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.enums import AssetType
from app.models.reference import SchemeHolding
from app.services.fund_classification import AssetClass, classify_fund
from app.services.fund_page.debt_composition import DEBT_LABELS, build_debt_profile, rating_allocation, maturity_allocation
from app.services.analytics.cap_allocation import build_cap_allocation
from app.services.analytics.lookthrough import get_disclosure_scope, get_lookthrough_table, build_lookthrough_table
from app.services.analytics.schemas import (
    AssetAllocationClass, AssetAllocationClassFund, AssetAllocationOuter, AssetAllocationVariant,
    AssetAllocationSummary, CoverageFund,
    AllocationRowOut, DebtLookThrough, DebtCoverage, DebtMetricCoverage, DebtTypeRow, DebtCreditFund,
)

# Cash is part of Debt; unclassified and positive derivative positions are Others.
ASSET_CLASS_MAP = {
    AssetType.EQUITY_DOMESTIC: "equity", AssetType.EQUITY_INTERNATIONAL: "equity",
    AssetType.REIT_INVIT: "real_estate", AssetType.DEBT: "debt",
    AssetType.GOLD_SILVER: "gold", AssetType.CASH_EQUIVALENT: "debt",
    AssetType.DERIVATIVE: "others", AssetType.OTHER: "others",
}
CLASS_KEYS = ("equity", "debt", "gold", "real_estate", "others")
ZERO = Decimal(0)


def _mixes_from_scope(scope) -> dict:
    """Disclosed mix per scheme from the rows the scope already loaded (no extra query: the shared-scope test forbids one)."""
    from dataclasses import replace
    from app.services.fund_classification import LookThroughMix
    by_batch = {b.id: (sid, b.as_of_date) for sid, b in scope.selected.items()}
    equity_types = {AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL}
    debt_types = {AssetType.DEBT, AssetType.CASH_EQUIVALENT}
    mixes: dict = {}
    for row in scope.raw_rows:
        found = by_batch.get(row.batch_id)
        if found is None or row.pct_to_nav is None or row.pct_to_nav <= 0:
            continue
        if row.asset_type not in equity_types | debt_types:
            continue
        sid, as_of = found
        mix = mixes.get(sid, LookThroughMix(ZERO, ZERO, ZERO, as_of, ZERO))
        mixes[sid] = replace(
            mix,
            equity_pct=mix.equity_pct + (row.pct_to_nav if row.asset_type in equity_types else 0),
            debt_pct=mix.debt_pct + (row.pct_to_nav if row.asset_type in debt_types else 0),
            equity_domestic_pct=mix.equity_domestic_pct + (row.pct_to_nav if row.asset_type == AssetType.EQUITY_DOMESTIC else 0),
        )
    return mixes


def build_debt_lookthrough(db: Session, scope) -> DebtLookThrough | None:
    mixes = _mixes_from_scope(scope)
    funds = {
        sid: classify_fund(scope.schemes[sid].sebi_category, scope.schemes[sid].name, mix=mixes.get(sid))
        for sid, value in scope.values.items() if value > ZERO and sid in scope.schemes
    }
    funds = {sid: classified for sid, classified in funds.items() if classified.asset_class == AssetClass.DEBT}
    if not funds:
        return None
    total = sum((scope.values[sid] for sid in funds), ZERO)
    types, ratings, maturities, credit_funds = {}, {}, {}, []
    numerators = {"ytm": ZERO, "modified_duration": ZERO}
    denominators = {"ytm": ZERO, "modified_duration": ZERO}
    metric_counts = dict.fromkeys(numerators, 0)
    for sid, classified in funds.items():
        value = scope.values[sid]
        cutoff = scope.nav_dates.get(sid)
        if cutoff is not None:
            profile = build_debt_profile(db, scope.schemes[sid], cutoff)
            for metric in numerators:
                number = getattr(profile, metric)
                if number is not None:
                    numerators[metric] += value * number
                    denominators[metric] += value
                    metric_counts[metric] += 1
        key = classified.debt_type.value if classified.debt_type else "unknown"
        types.setdefault(key, []).append(AssetAllocationClassFund(
            scheme_id=sid, scheme_name=scope.schemes[sid].name,
            value=value, percentage=value / total * 100))
        batch = scope.selected.get(sid)
        if batch is None:
            continue
        rows = db.query(SchemeHolding).filter(SchemeHolding.batch_id == batch.id).all()
        for allocation, target in (
            (rating_allocation(rows), ratings),
            (maturity_allocation(rows, batch.as_of_date, "medium_long"), maturities),
        ):
            for row in allocation:
                label, amount = target.get(row.key, (row.label, ZERO))
                target[row.key] = (label, amount + value * row.percentage / 100)
        share = sum((row.percentage for row in rating_allocation(rows) if row.key in {"aa", "a_and_below"}), ZERO)
        if share > ZERO:
            credit_funds.append(DebtCreditFund(
                scheme_id=sid, scheme_name=scope.schemes[sid].name, debt_type=key,
                value=value * share / 100, percentage=share))
    def allocations(totals):
        return [AllocationRowOut(key=key, label=label, percentage=value / total * 100)
                for key, (label, value) in totals.items()]
    weighted = {metric: numerators[metric] / denominator if denominator else None
                for metric, denominator in denominators.items()}
    metric_coverage = {metric: DebtMetricCoverage(
        funds_total=len(funds), funds_with_metric=metric_counts[metric],
        value_pct=denominator / total * 100,
    ) for metric, denominator in denominators.items()}
    duration = weighted["modified_duration"]
    return DebtLookThrough(
        weighted_ytm=weighted["ytm"], weighted_modified_duration=duration,
        ytm_coverage=metric_coverage["ytm"], duration_coverage=metric_coverage["modified_duration"],
        rate_shock_1pct=-(duration / 100) * total if duration is not None else None,
        by_type=[DebtTypeRow(key=key, label=DEBT_LABELS.get(key, "Unknown"),
            value=sum((fund.value for fund in members), ZERO),
            percentage=sum((fund.value for fund in members), ZERO) / total * 100,
            funds=sorted(members, key=lambda fund: (-fund.value, str(fund.scheme_id))))
            for key, members in sorted(types.items())],
        by_rating=allocations(ratings), by_maturity=allocations(maturities),
        credit_funds=sorted(credit_funds, key=lambda fund: (-fund.value, str(fund.scheme_id))),
        coverage=DebtCoverage(funds_total=len(funds), funds_looked_through=sum(sid in scope.selected for sid in funds)),
    )


async def compute_asset_allocation(
    db: Session, household_member_ids: list[uuid.UUID],
) -> AssetAllocationSummary:
    scope = await get_disclosure_scope(db, household_member_ids)
    table = await get_lookthrough_table(db, household_member_ids)
    by_batch = {b.id: sid for sid, b in scope.selected.items()}
    # Arbitrage is decided by heading or name, never by a disclosed mix, so no extra disclosure query is made here
    # (the shared-scope test forbids one).
    arbitrage = {sid for sid in scope.selected if classify_fund(
        scope.schemes[sid].sebi_category, scope.schemes[sid].name,
    ).asset_class is AssetClass.ARBITRAGE}
    equity_types = {kind for kind, cls in ASSET_CLASS_MAP.items() if cls == "equity"}

    def variant(as_cash):
        amounts = {key: ZERO for key in CLASS_KEYS}
        if as_cash and arbitrage:
            amounts["arbitrage"] = ZERO
        equity_rows = []
        by_fund = {key: {} for key in amounts}
        for row in scope.raw_rows:
            sid = by_batch[row.batch_id]
            if as_cash and sid in arbitrage:
                continue
            key = ASSET_CLASS_MAP[row.asset_type]
            # Signed short/memo positions cannot reduce Others below zero.
            if key == "others" and row.pct_to_nav < 0:
                continue
            if key:
                part = scope.values[sid] * row.pct_to_nav / 100
                amounts[key] += part
                by_fund[key][sid] = by_fund[key].get(sid, ZERO) + part
            if key == "equity":
                equity_rows.append(row)
        if as_cash:
            if arbitrage:
                amounts["arbitrage"] = sum((scope.values[sid] for sid in arbitrage), ZERO)
            for sid in arbitrage:
                by_fund["arbitrage"][sid] = scope.values[sid]
        equity_table = build_lookthrough_table(replace(scope, raw_rows=equity_rows))
        cap = build_cap_allocation(db, equity_table, equity_types)
        included_value = sum(amounts.values(), ZERO)
        def pct(value):
            return value / included_value * 100 if included_value else ZERO
        def covered_pct(value):
            return value / scope.covered * 100 if scope.covered else ZERO
        def class_funds(key):
            # Only funds with a positive part are listed, and shares are over the sum of those
            # positive parts: a negative line (e.g. a short/derivative-like row) would otherwise
            # push a share above 100, below 0, or make it 0% when the class total nets to 0.
            parts = sorted(((sid, part) for sid, part in by_fund[key].items() if part > 0),
                           key=lambda item: (-item[1], str(item[0])))
            positive_total = sum((part for _, part in parts), ZERO)
            return [AssetAllocationClassFund(scheme_id=sid, scheme_name=scope.schemes[sid].name, value=part,
                                             percentage=part / positive_total * 100)
                    for sid, part in parts]
        return AssetAllocationVariant(
            classes=[AssetAllocationClass(key=key, value=value, percentage=pct(value), funds=class_funds(key))
                     for key, value in amounts.items()],
            equity_outer=[AssetAllocationOuter(key=b.key, value=b.value, percentage=covered_pct(b.value)) for b in cap.buckets],
            cap_allocation=cap,
        )
    disclosed = variant(False)
    return AssetAllocationSummary(
        debt=build_debt_lookthrough(db, scope),
        as_disclosed=disclosed, arbitrage_as_cash=variant(True) if arbitrage else disclosed,
        total_portfolio_value=scope.total, covered_value=scope.covered,
        nav_as_of=table.nav_as_of, holdings_as_of=table.holdings_as_of,
        coverage=scope.coverage, hide_headlines=table.hide_headlines,
        excluded_share=sum((scope.values[by_batch[r.batch_id]] * r.pct_to_nav / 100
                            for r in scope.raw_rows if ASSET_CLASS_MAP[r.asset_type] == "others" and r.pct_to_nav < 0), ZERO) / scope.total * 100 if scope.total else ZERO,  # same denominator (total portfolio value) as every other section's banner
        arbitrage_funds=[CoverageFund(scheme_id=sid, scheme_name=scope.schemes[sid].name) for sid in scope.selected if sid in arbitrage],
    )
