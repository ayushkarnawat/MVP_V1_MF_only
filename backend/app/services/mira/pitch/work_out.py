"""Pure Decimal IRR/CAGR calculation for Pitch Check."""
from decimal import Decimal, ROUND_HALF_UP


def work_out(pay, years: int, get, year: int) -> Decimal:
    """Yearly rate (%) where `pay` paid at t=0..years-1 grows to `get` at `year`."""
    pay_d = Decimal(str(pay))
    get_d = Decimal(str(get))
    n_pay = int(years)
    t_end = int(year)
    if pay_d <= 0 or get_d <= 0 or n_pay <= 0 or t_end < n_pay:
        return Decimal('0.0')

    total_paid = pay_d * n_pay
    if get_d == total_paid:
        return Decimal('0.0')

    lo = Decimal('-0.90')
    hi = Decimal('2.00')
    for _ in range(70):
        mid = (lo + hi) / 2
        base = Decimal('1') + mid
        fv = sum((pay_d * (base ** (t_end - t)) for t in range(n_pay)), Decimal('0'))
        if fv < get_d:
            lo = mid
        else:
            hi = mid

    rate_pct = ((lo + hi) / 2) * Decimal('100')
    return rate_pct.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
