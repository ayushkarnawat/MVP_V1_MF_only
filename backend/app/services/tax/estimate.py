"""Pure, per-member estimates from classified realised parts and dated rules."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from uuid import UUID

from app.services.tax.classes import TaxClass
from app.services.tax.availability import SURCHARGE_NOT_INCLUDED
from app.services.tax.profiles import TaxProfileView
from app.services.tax.replay import RealisedPart
from app.services.tax.rules import TaxRule
from app.services.tax.whatif_math import set_off_gains

Bucket = Literal['equity_st', 'equity_lt', 'slab', 'other_lt']
LineKey = Literal['ltcg_above_exemption', 'equity_stcg', 'slab_gains', 'surcharge', 'cess']
ZERO = Decimal('0')
BUCKETS: tuple[Bucket, ...] = ('equity_st', 'equity_lt', 'slab', 'other_lt')


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class EstimateLine:
    key: LineKey
    amount: Decimal | None
    rate: Decimal | None


@dataclass(frozen=True)
class MemberEstimate:
    member_id: UUID
    buckets: dict[Bucket, Decimal | None]
    exemption: Decimal
    exempt_used: Decimal | None
    lt_taxable: Decimal | None
    lines: list[EstimateLine]
    total: Decimal | None
    slab_missing: bool
    slab_gain_untaxed: Decimal
    surcharge_notice: str | None = None


def bucket_for(part: RealisedPart) -> Bucket | None:
    if not part.cost_known or part.purchase_date is None or part.term == 'unknown' or part.gain is None:
        return None
    if part.tax_class is None:
        raise ValueError('A known realised part must carry its tax class')
    if part.slab_based:
        return 'slab'
    if part.tax_class == TaxClass.EQUITY_ORIENTED:
        return 'equity_lt' if part.term == 'long' else 'equity_st'
    if part.term == 'long':
        return 'other_lt'
    return 'slab'


def estimate_member(member_id: UUID, parts: Sequence[RealisedPart], rules: Mapping[Bucket, TaxRule],
                    profile: TaxProfileView | None) -> MemberEstimate:
    return _estimate(member_id, parts, rules, profile)


def _estimate(member_id, parts, rules, profile, dated_rules=None) -> MemberEstimate:
    # The report supplies the actual rule for each sale; the public pure API uses
    # its supplied bucket snapshots. No rate is inferred from a version label.
    grouped = {key: [] for key in BUCKETS}
    for i, part in enumerate(parts):
        bucket = bucket_for(part)
        if bucket is not None:
            grouped[bucket].append((part, dated_rules[i] if dated_rules is not None else rules[bucket]))
    net = {key: sum((p.gain for p, _ in rows), ZERO) for key, rows in grouped.items()}
    buckets = {key: max(value, ZERO) for key, value in net.items()}
    long_total = buckets['equity_lt'] + buckets['other_lt']
    adjusted = set_off_gains(net['equity_st'], long_total, net['slab'])
    buckets['equity_st'], buckets['slab'] = adjusted.short_gain, adjusted.slab_gain
    reduction = long_total - adjusted.long_gain
    # Retain the dated-rate buckets; consume equity gains before other long-term
    # gains, and only then apply the member's equity exemption.
    for key in ('equity_lt', 'other_lt'):
        used = min(buckets[key], reduction)
        buckets[key] -= used
        reduction -= used
    equity_rule = rules.get('equity_lt')
    exemption = (equity_rule.ltcg_exemption or ZERO) if equity_rule else ZERO
    exempt_used = min(exemption, buckets['equity_lt'])
    taxes = dict.fromkeys(BUCKETS, ZERO)
    rates = {key: set() for key in BUCKETS}
    surcharge = cess = ZERO
    surcharge_rates = set()
    slab_rate = profile.slab_rate if profile is not None else None
    surcharge_rate = (profile.surcharge_rate or ZERO) if profile is not None else ZERO
    missing = buckets['slab'] > ZERO and slab_rate is None
    for key, rows in grouped.items():
        remaining = buckets[key]
        exempt_left = exempt_used if key == 'equity_lt' else ZERO
        for part, rule in rows:
            gain = min(max(part.gain, ZERO), remaining)
            remaining -= gain
            exempt = min(exempt_left, gain)
            exempt_left -= exempt
            gain -= exempt
            rate = slab_rate if key == 'slab' else rule.stcg_rate if key == 'equity_st' else rule.ltcg_rate
            if rate is None:
                continue
            rates[key].add(rate)
            tax = gain * rate
            cap_rate = surcharge_rate if key == 'slab' or rule.surcharge_cap is None else min(surcharge_rate, rule.surcharge_cap)
            extra = tax * cap_rate
            if tax:
                surcharge_rates.add(cap_rate)
            taxes[key] += tax
            surcharge += extra
            cess += (tax + extra) * (rule.cess_rate or ZERO)
    def rate_for(*keys):
        values = set().union(*(rates[key] for key in keys))
        return next(iter(values)) if len(values) == 1 else None
    lines = [EstimateLine('ltcg_above_exemption', money(taxes['equity_lt']+taxes['other_lt']), rate_for('equity_lt','other_lt')),
             EstimateLine('equity_stcg', money(taxes['equity_st']), rate_for('equity_st')),
             EstimateLine('slab_gains', None if missing else money(taxes['slab']), slab_rate),
             EstimateLine('surcharge', money(surcharge), next(iter(surcharge_rates)) if len(surcharge_rates) == 1 else None),
             EstimateLine('cess', money(cess), equity_rule.cess_rate if equity_rule else None)]
    return MemberEstimate(member_id, buckets, exemption, exempt_used, buckets['equity_lt']-exempt_used,
        lines, sum((line.amount or ZERO for line in lines), ZERO), missing, buckets['slab'] if missing else ZERO,
        SURCHARGE_NOT_INCLUDED if (profile is None or profile.surcharge_rate is None)
        and sum(taxes.values(), ZERO) > ZERO else None)
