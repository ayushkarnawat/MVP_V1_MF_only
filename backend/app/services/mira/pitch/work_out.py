"""Pure Decimal IRR/CAGR calculation for Pitch Check."""
from decimal import Decimal, ROUND_HALF_UP


def work_out(pay, years: int, get, year: int, *, monthly: bool = False) -> Decimal:
    """Yearly rate (%) where `pay` paid over `years` grows to `get` at `year`."""
    pay_d = Decimal(str(pay))
    get_d = Decimal(str(get))
    n_pay = int(years)
    t_end = int(year)
    if pay_d <= 0 or get_d <= 0 or n_pay <= 0 or t_end < n_pay:
        raise ValueError('invalid_work_out_inputs')

    total_paid = pay_d * (n_pay * 12 if monthly else n_pay)
    if get_d == total_paid:
        return Decimal('0.0')

    def _fv(rate: Decimal) -> Decimal:
        base = Decimal('1') + rate
        if monthly:
            n_months = n_pay * 12
            end_months = t_end * 12
            return sum((pay_d * (base ** (Decimal(end_months - m) / Decimal('12'))) for m in range(n_months)), Decimal('0'))
        return sum((pay_d * (base ** (t_end - t)) for t in range(n_pay)), Decimal('0'))

    lo = Decimal('-0.50')
    hi = Decimal('2.00')
    if get_d < _fv(lo) or get_d > _fv(hi):
        raise ValueError('rate_out_of_range')

    for _ in range(70):
        mid = (lo + hi) / 2
        if _fv(mid) < get_d:
            lo = mid
        else:
            hi = mid

    rate_pct = ((lo + hi) / 2) * Decimal('100')
    return rate_pct.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
