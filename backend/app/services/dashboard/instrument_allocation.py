from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Sequence

from app.core.decimal_utils import quantize_amount
from app.services.dashboard.portfolio_schemas import InstrumentBucketOut, zero_unsigned
from app.services.dashboard.schemas import HoldingRow
from app.services.dashboard.xirr import DashboardXirrSummary
from app.services.home.allocation import Allocation, bucket_class
from app.services.dashboard.household_wealth import HouseholdWealth, rounded_shares, wealth_amounts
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

    def bucket(label: str, rows: Sequence[HoldingRow], xirr: str | None) -> InstrumentBucketOut:
        value = sum((quantize_amount(Decimal(row.current_value)) for row in rows), Decimal('0.00'))
        invested = sum((quantize_amount(Decimal(row.amount_invested)) for row in rows), Decimal('0.00'))
        return InstrumentBucketOut(label=label, status='live', current_value=value,
            percentage=Decimal('0.0'),
            invested=invested, gain_loss=zero_unsigned(value - invested), xirr=xirr)

    result = [bucket('Mutual Funds', mutual, None if gold else xirr_summary.lifetime_xirr)]
    for label in _COMING_SOON_LABELS:
        if label == 'Gold' and gold:
            gold_bucket = bucket(label, gold, None)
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
        for label, key, flag in (('Mutual Funds', 'mutual_funds', None),
                                 ('Gold', 'gold', 'gold'), ('Real Estate', 'real_estate_net', 'real_estate')):
            row = next(r for r in result if r.label == label)
            if flag is not None and flag not in enabled_assets and not (key == 'gold' and amounts[key] != 0):
                row.status = 'coming_soon'
                row.current_value = row.percentage = row.invested = row.gain_loss = row.xirr = None
                continue
            row.status = 'live'
            row.current_value = amounts[key]
            if row.invested is not None:
                gain_value = (sum((quantize_amount(Decimal(holding.current_value)) for holding in gold),
                                  Decimal('0.00')) if key == 'gold' else row.current_value)
                row.gain_loss = zero_unsigned(gain_value - row.invested)
        if isinstance(wealth, HouseholdWealth):
            property_bucket = next(row for row in result if row.label == 'Real Estate')
            if property_bucket.status == 'live':
                property_bucket.invested = (quantize_amount(wealth.property_invested)
                    if wealth.property_invested is not None else None)
                property_bucket.gain_loss = (zero_unsigned(quantize_amount(wealth.property_gain))
                    if wealth.property_gain is not None else None)
                # Value here is net of loans, but cost and gain are on the gross price. With a loan the three would not add up
                # (value 1.2 Cr, invested 1.8 Cr, gain +20 L), so show a dash instead of figures that contradict each other.
                if (property_bucket.invested is not None and property_bucket.gain_loss is not None
                        and property_bucket.current_value is not None
                        and abs((property_bucket.invested + property_bucket.gain_loss) - property_bucket.current_value) > Decimal('1')):
                    property_bucket.invested = property_bucket.gain_loss = None
    values = {row.label: (row.current_value or Decimal('0')).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
              for row in result if row.status == 'live'}
    if wealth is not None:
        # Only the property bucket takes its value from the wealth object (net of loans). Mutual-fund and gold buckets keep
        # their own values: gold funds belong to the Gold bucket here but to Mutual Funds in the wealth bar, by design.
        for row in wealth.classes:
            if row.key == 'real_estate_net' and row.tracked and 'Real Estate' in values:
                values['Real Estate'] = Decimal(row.value_rupees)
    shares = rounded_shares(values)
    for row in result:
        if row.status == 'live':
            row.percentage = shares.get(row.label, Decimal('0.0'))
    return result
