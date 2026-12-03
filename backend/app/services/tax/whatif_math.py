"""Pure Decimal arithmetic for hypothetical sales and comparisons."""
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal, ROUND_HALF_UP, localcontext
from typing import Literal

ZERO = Decimal(0)
ONE = Decimal(1)


@dataclass(frozen=True)
class LotSale:
    cost: Decimal
    value: Decimal
    long_term: bool
    grandfather_value: Decimal | None
    rate_key: Literal['equity', 'slab']
    exit_load: Decimal = ZERO


@dataclass(frozen=True)
class TaxRates:
    stcg: Decimal
    ltcg: Decimal
    exemption: Decimal
    slab: Decimal | None
    surcharge: Decimal
    cess: Decimal
    stt: Decimal
    stamp: Decimal
    slab_surcharge: Decimal | None = None


@dataclass(frozen=True)
class SetOff:
    short_gain: Decimal
    long_gain: Decimal
    slab_gain: Decimal


@dataclass(frozen=True)
class TaxLines:
    long_tax: Decimal
    short_tax: Decimal
    slab_tax: Decimal
    surcharge: Decimal
    cess: Decimal
    total: Decimal


@dataclass(frozen=True)
class ReinvestLines:
    stt: Decimal
    stamp_duty: Decimal
    reinvestable: Decimal


@dataclass(frozen=True)
class HorizonResult:
    keep_value: Decimal
    switch_value: Decimal
    keep_tax: Decimal
    switch_tax: Decimal
    keep_after_tax: Decimal
    switch_after_tax: Decimal
    difference: Decimal


class NoBreakEven(ValueError):
    pass


def cost_for_tax(actual_cost: Decimal, grandfather_value: Decimal | None,
                 sale_value: Decimal) -> Decimal:
    return actual_cost if grandfather_value is None else max(actual_cost, min(grandfather_value, sale_value))


def set_off_gains(short: Decimal, long: Decimal, slab: Decimal = ZERO) -> SetOff:
    """Net short-term losses against long-term gains before exemptions."""
    if short < ZERO:
        long += short
    return SetOff(max(short, ZERO), max(long, ZERO), max(slab, ZERO))


def long_term_buckets_after_set_off(short: Decimal, equity_long: Decimal,
                                    other_long: Decimal) -> tuple[Decimal, Decimal]:
    """Net signed LT buckets, retaining the equity-first loss allocation."""
    long_gain = set_off_gains(short, equity_long + other_long).long_gain
    equity_positive = max(equity_long, ZERO)
    reduction = equity_positive + max(other_long, ZERO) - long_gain
    equity_remaining = equity_positive - min(equity_positive, reduction)
    return equity_remaining, long_gain - equity_remaining


def gains_after_set_off(lots: Sequence[LotSale]) -> SetOff:
    short = long = slab = ZERO
    for lot in lots:
        proceeds = lot.value - lot.exit_load
        gain = proceeds - cost_for_tax(lot.cost, lot.grandfather_value, proceeds)
        if lot.rate_key == 'slab':
            slab += gain
        elif lot.long_term:
            long += gain
        else:
            short += gain
    return set_off_gains(short, long, slab)


def tax_on_sale(lots: Sequence[LotSale], rates: TaxRates) -> TaxLines:
    gains = gains_after_set_off(lots)
    if any(lot.rate_key == 'slab' for lot in lots) and rates.slab is None:
        raise ValueError('slab_missing')
    long = max(gains.long_gain - max(rates.exemption, ZERO), ZERO) * rates.ltcg
    short = gains.short_gain * rates.stcg
    slab = gains.slab_gain * (rates.slab if rates.slab is not None else ZERO)
    base = long + short + slab
    surcharge = (long + short) * rates.surcharge + slab * (
        rates.surcharge if rates.slab_surcharge is None else rates.slab_surcharge)
    cess = (base + surcharge) * rates.cess
    return TaxLines(long, short, slab, surcharge, cess, base + surcharge + cess)


def round_rupee(x: Decimal) -> Decimal:
    return x.quantize(ONE, rounding=ROUND_HALF_UP)


def reinvestable(sale_value: Decimal, exit_load: Decimal, stt: Decimal,
                 tax_rounded: Decimal, stamp: Decimal) -> ReinvestLines:
    available = sale_value - exit_load - stt - tax_rounded
    amount = round_rupee(available / (ONE + stamp))
    return ReinvestLines(stt, available - amount, amount)


def grow(amount: Decimal, cagr: Decimal, years: Decimal) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = 40
        return amount * (ONE + cagr) ** years


def compare_at_horizon(keep: Sequence[LotSale], switch: Sequence[LotSale],
                       keep_cagr: Decimal, switch_cagr: Decimal, horizon_months: int,
                       rates_keep: TaxRates, rates_switch: TaxRates) -> HorizonResult:
    years = Decimal(horizon_months) / 12
    grown_keep = [replace(lot, value=grow(lot.value, keep_cagr, years), exit_load=ZERO) for lot in keep]
    # Projection sales are valued the day after the anniversary (owner ruling).
    grown_switch = [replace(lot, value=grow(lot.value, switch_cagr, years),
                            long_term=horizon_months >= 12, exit_load=ZERO) for lot in switch]
    keep_value = sum((lot.value for lot in grown_keep), ZERO)
    switch_value = sum((lot.value for lot in grown_switch), ZERO)
    keep_tax = tax_on_sale(grown_keep, rates_keep).total
    switch_tax = tax_on_sale(grown_switch, rates_switch).total
    keep_after = keep_value - keep_tax
    switch_after = switch_value - switch_tax
    return HorizonResult(keep_value, switch_value, keep_tax, switch_tax,
                         keep_after, switch_after, switch_after - keep_after)


def difference_per_year(difference: Decimal, keep_after_tax: Decimal, years: int) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = 40
        return ((keep_after_tax + difference) / keep_after_tax) ** (ONE / years) - ONE


def break_even(f: Callable[[Decimal], Decimal], lo: Decimal = ZERO,
               hi: Decimal = Decimal('.5'), tol: Decimal = Decimal('1e-10')) -> Decimal:
    low, high = f(lo), f(hi)
    if low == ZERO:
        return lo
    if high == ZERO:
        return hi
    if (low > ZERO) == (high > ZERO):
        raise NoBreakEven('No break-even in the supplied interval')
    while hi - lo > tol:
        mid = (lo + hi) / 2
        value = f(mid)
        if value == ZERO:
            return mid
        if (value > ZERO) == (low > ZERO):
            lo, low = mid, value
        else:
            hi = mid
    return (lo + hi) / 2


def sensitivity_grid(f: Callable[[Decimal, Decimal], Decimal], keep_cagr: Decimal,
                     switch_cagr: Decimal) -> list[list[Decimal]]:
    return [[f(keep_cagr + Decimal(k) / 100, switch_cagr + Decimal(s) / 100)
             for s in range(-3, 2)] for k in range(-2, 3)]


def projection(f: Callable[[int], Decimal], horizon_years: int) -> list[Decimal]:
    return [f(year) for year in range(1, horizon_years + 1)]
