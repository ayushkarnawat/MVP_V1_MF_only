from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Sequence

from app.core.decimal_utils import quantize_amount
from app.services.dashboard.portfolio_schemas import InstrumentBucketOut, zero_unsigned
from app.services.dashboard.schemas import HoldingRow
from app.services.dashboard.xirr import DashboardXirrSummary
from app.services.home.allocation import Allocation, bucket_class
from app.services.dashboard.household_wealth import wealth_amounts
from app.schemas.qa_fixes import ContractBWealth


_COMING_SOON_LABELS = (
    "Direct Stocks", "US Stocks", "FDs & Bonds", "Debt", "Gold", "Real Estate", "Others",
)


def compute_instrument_allocation(
    holdings: Sequence[HoldingRow], xirr_summary: DashboardXirrSummary, *,
    wealth: ContractBWealth | None = None, allocation: Allocation | None = None,
    enabled_assets: Sequence[str] = ('gold', 'real_estate'),
) -> list[InstrumentBucketOut]:
    valued = [row for row in holdings if not row.nav_unavailable and row.current_value is not None]
    gold = [row for row in valued if bucket_class(row.sebi_category or '', row.scheme_name) == 'gold']
    gold_ids = {id(row) for row in gold}
    mutual = [row for row in valued if id(row) not in gold_ids]
    total = sum((quantize_amount(Decimal(row.current_value)) for row in valued), Decimal('0.00'))

    def bucket(label: str, rows: Sequence[HoldingRow], xirr: str | None) -> InstrumentBucketOut:
        value = sum((quantize_amount(Decimal(row.current_value)) for row in rows), Decimal('0.00'))
        invested = sum((quantize_amount(Decimal(row.amount_invested)) for row in rows), Decimal('0.00'))
        return InstrumentBucketOut(label=label, status='live', current_value=value,
            percentage=(value / total * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if total else Decimal('0.00'),
            invested=invested, gain_loss=zero_unsigned(value - invested), xirr=xirr)

    result = [bucket('Mutual Funds', mutual, None if gold else xirr_summary.lifetime_xirr)]
    for label in _COMING_SOON_LABELS:
        if label == 'Gold' and gold:
            gold_bucket = bucket(label, gold, None)
            gold_bucket.percentage = Decimal('100.00') - result[0].percentage if total else Decimal('0.00')
            result.append(gold_bucket)
        else:
            result.append(InstrumentBucketOut(label=label, status='coming_soon', current_value=None,
                percentage=None, invested=None, gain_loss=None, xirr=None))
    if allocation is not None:
        amounts = {key: quantize_amount(value) for key, value in wealth_amounts(allocation).items()}
        if valued:
            amounts['mutual_funds'] = result[0].current_value
            fund_gold = sum((quantize_amount(Decimal(row.current_value)) for row in gold), Decimal('0.00'))
            sources = allocation.by_source.get('gold', {})
            manual_gold = sum((value for source, value in sources.items()
                               if source not in {'mf_folios', 'gold_inside_other_funds'}), Decimal('0.00'))
            amounts['gold'] = fund_gold + quantize_amount(manual_gold)
        total = sum(amounts.values(), Decimal('0.00'))
        for label, key, flag in (('Mutual Funds', 'mutual_funds', None),
                                 ('Gold', 'gold', 'gold'), ('Real Estate', 'real_estate_net', 'real_estate')):
            row = next(r for r in result if r.label == label)
            if flag is not None and flag not in enabled_assets and not (key == 'gold' and amounts[key] != 0):
                row.status = 'coming_soon'
                row.current_value = row.percentage = row.invested = row.gain_loss = row.xirr = None
                continue
            row.status = 'live'
            row.current_value = amounts[key]
            # A class below zero (property loans above value) must not push another class past 100%:
            # percentages are shares of the positive classes only, and a negative class shows 0.
            share_base = sum((max(value, Decimal('0.00')) for value in amounts.values()), Decimal('0.00'))
            row.percentage = (max(row.current_value, Decimal('0.00')) / share_base * 100).quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP) if share_base else Decimal('0.00')
            if row.invested is not None:
                gain_value = (sum((quantize_amount(Decimal(holding.current_value)) for holding in gold),
                                  Decimal('0.00')) if key == 'gold' else row.current_value)
                row.gain_loss = zero_unsigned(gain_value - row.invested)
        gold_bucket = next(row for row in result if row.label == 'Gold')
        if total and amounts['real_estate_net'] == 0 and gold_bucket.status == 'live':
            gold_bucket.percentage = Decimal('100.00') - result[0].percentage
    return result
