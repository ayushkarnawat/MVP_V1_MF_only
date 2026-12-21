"""Pure Scorer V2 metric definitions shared with Explore.

Callers align dates, supply effective annual risk-free rates, and gate history
and peer eligibility. All arithmetic uses a private 50-digit Decimal context.
"""
from collections.abc import Sequence
from datetime import date
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from typing import Literal

HALF_LIFE_MONTHS = 36
PE_SAFE = Decimal("1.30")
PE_ZERO = Decimal("1.80")
MIN_DOWN_MONTHS = 12
CAPTURE_BOUNDS = (Decimal("20"), Decimal("200"))

__all__ = [
    "HALF_LIFE_MONTHS", "PE_SAFE", "PE_ZERO", "MIN_DOWN_MONTHS", "CAPTURE_BOUNDS",
    "rolling_returns", "recency_weights", "weighted_median", "hit_rate",
    "capture", "capture_ratio", "information_ratio", "monthly_rate", "sortino",
    "alpha", "beta", "r_squared", "max_drawdown", "percentile_average_rank", "pe_score", "tracking_error",
]


def rolling_returns(prices: Sequence[tuple[date, Decimal]], h_months: int) -> list[Decimal]:
    """Annualised return fractions for consecutive monthly prices, oldest first.

    Unlike the fund-page helper, any non-positive price invalidates all windows.
    """
    with localcontext() as ctx:
        ctx.prec = 50
        if h_months < 1:
            raise ValueError("h_months must be positive")
        for previous, current in zip(prices, prices[1:]):
            if current[0].year * 12 + current[0].month != previous[0].year * 12 + previous[0].month + 1:
                raise ValueError("prices must be consecutive calendar months, oldest first")
        if any(value <= 0 for _, value in prices):
            return []
        exponent = Decimal(12) / Decimal(h_months)
        result = []
        for i in range(h_months, len(prices)):
            ratio = prices[i][1] / prices[i - h_months][1]
            result.append((ratio if h_months == 12 else ratio ** exponent) - Decimal(1))
        return result


def recency_weights(n: int, half_life_months: int = HALF_LIFE_MONTHS) -> list[Decimal]:
    """Normalised fractional weights, oldest first; latest month has age zero."""
    with localcontext() as ctx:
        ctx.prec = 50
        if n < 0 or half_life_months <= 0:
            raise ValueError("n must be nonnegative and half_life_months positive")
        if n == 0:
            return []
        weights = [Decimal("0.5") ** (Decimal(n - 1 - i) / Decimal(half_life_months)) for i in range(n)]
        total = sum(weights, Decimal(0))
        return [weight / total for weight in weights]


def weighted_median(values: Sequence[Decimal], weights: Sequence[Decimal]) -> Decimal | None:
    """First value reaching half the total weight; output retains input units."""
    with localcontext() as ctx:
        ctx.prec = 50
        if not values or len(values) != len(weights) or any(w < 0 for w in weights):
            return None
        total = sum(weights, Decimal(0))
        if total == 0:
            return None
        cumulative = Decimal(0)
        for value, weight in sorted(zip(values, weights), key=lambda pair: pair[0]):
            cumulative += weight
            if cumulative * Decimal(2) >= total:
                return value
        return None


def hit_rate(fund: Sequence[Decimal], bench: Sequence[Decimal],
             weights: Sequence[Decimal] | None = None) -> Decimal | None:
    """Weighted strict outperformance frequency, a fraction from zero to one.

    Explicit weights are used as supplied; default weights are normalised recency weights.
    """
    with localcontext() as ctx:
        ctx.prec = 50
        if not fund or len(fund) != len(bench):
            return None
        if weights is None:
            weights = recency_weights(len(fund))
        if len(weights) != len(fund):
            return None
        return sum((w for f, b, w in zip(fund, bench, weights) if f > b), Decimal(0))


def capture(fund: Sequence[Decimal], bench: Sequence[Decimal],
            direction: Literal["up", "down"]) -> Decimal | None:
    """Ratio of monthly geometric means in percent points; input returns are fractions."""
    with localcontext() as ctx:
        ctx.prec = 50
        if direction not in ("up", "down"):
            raise ValueError("direction must be up or down")
        if len(fund) != len(bench):
            return None
        pairs = [(f, b) for f, b in zip(fund, bench)
                 if (b > 0 if direction == "up" else b < 0)]
        if not pairs or any(Decimal(1) + r <= 0 for pair in pairs for r in pair):
            return None
        fund_product = bench_product = Decimal(1)
        for f, b in pairs:
            fund_product *= Decimal(1) + f
            bench_product *= Decimal(1) + b
        exponent = Decimal(1) / Decimal(len(pairs))
        bench_mean = bench_product ** exponent - Decimal(1)
        if bench_mean == 0:
            return None
        return (fund_product ** exponent - Decimal(1)) / bench_mean * Decimal(100)


def capture_ratio(fund: Sequence[Decimal], bench: Sequence[Decimal], *,
                  min_down_months: int = MIN_DOWN_MONTHS,
                  bounds: tuple[Decimal, Decimal] = CAPTURE_BOUNDS) -> Decimal | None:
    """Plain up/down capture ratio, using percent-point bounds and fractional returns."""
    with localcontext() as ctx:
        ctx.prec = 50
        if sum(b < 0 for b in bench) < min_down_months:
            return None
        up, down = capture(fund, bench, "up"), capture(fund, bench, "down")
        if up is None or down is None or down == 0:
            return None
        for value in (up, down):
            bounded = value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_EVEN)
            if not bounds[0] <= bounded <= bounds[1]:
                return None
        return up / down


def information_ratio(fund: Sequence[Decimal], bench: Sequence[Decimal]) -> Decimal | None:
    """Annualised plain ratio of mean active return to sample tracking error; inputs are fractions."""
    with localcontext() as ctx:
        ctx.prec = 50
        if len(fund) < 2 or len(fund) != len(bench):
            return None
        excess = [f - b for f, b in zip(fund, bench)]
        mean = sum(excess, Decimal(0)) / Decimal(len(excess))
        variance = sum(((e - mean) ** 2 for e in excess), Decimal(0)) / Decimal(len(excess) - 1)
        if variance == 0:
            return None
        return mean * Decimal(12) / (variance.sqrt() * Decimal(12).sqrt())


def tracking_error(fund: Sequence[Decimal], bench: Sequence[Decimal]) -> Decimal | None:
    """Annual sample tracking error as a fraction; monthly input returns are fractions."""
    with localcontext() as ctx:
        ctx.prec = 50
        if len(fund) < 2 or len(fund) != len(bench):
            return None
        excess = [f - b for f, b in zip(fund, bench)]
        mean = sum(excess, Decimal(0)) / Decimal(len(excess))
        variance = sum(((e - mean) ** 2 for e in excess), Decimal(0)) / Decimal(len(excess) - 1)
        return variance.sqrt() * Decimal(12).sqrt()


def monthly_rate(annual_rate: Decimal) -> Decimal | None:
    """Effective monthly rate fraction from an effective annual rate fraction."""
    with localcontext() as ctx:
        ctx.prec = 50
        if Decimal(1) + annual_rate <= 0:
            return None
        return (Decimal(1) + annual_rate) ** (Decimal(1) / Decimal(12)) - Decimal(1)


def sortino(returns: Sequence[Decimal], rf: Sequence[Decimal]) -> Decimal | None:
    """Plain annual Sortino ratio from return fractions and effective annual rf fractions.

    All rf observations contribute to their mean; their count need not match returns.
    """
    with localcontext() as ctx:
        ctx.prec = 50
        if not returns or not rf or any(Decimal(1) + r <= 0 for r in returns):
            return None
        annual_rf = sum(rf, Decimal(0)) / Decimal(len(rf))
        mar = monthly_rate(annual_rf)
        if mar is None:
            return None
        downside = sum((min(r - mar, Decimal(0)) ** 2 for r in returns), Decimal(0))
        dd = (downside / Decimal(len(returns))).sqrt() * Decimal(12).sqrt()
        if dd == 0:
            return None
        product = Decimal(1)
        for r in returns:
            product *= Decimal(1) + r
        cagr = product ** (Decimal(12) / Decimal(len(returns))) - Decimal(1)
        return (cagr - annual_rf) / dd


def _moments(fund: Sequence[Decimal], bench: Sequence[Decimal]) -> tuple[Decimal, Decimal, Decimal]:
    """Unscaled covariance and variances; caller validates lengths and supplies context."""
    fm = sum(fund, Decimal(0)) / Decimal(len(fund))
    bm = sum(bench, Decimal(0)) / Decimal(len(bench))
    covariance = sum(((f - fm) * (b - bm) for f, b in zip(fund, bench)), Decimal(0))
    fv = sum(((f - fm) ** 2 for f in fund), Decimal(0))
    bv = sum(((b - bm) ** 2 for b in bench), Decimal(0))
    return covariance, fv, bv


def alpha(fund: Sequence[Decimal], bench: Sequence[Decimal], rf: Sequence[Decimal]) -> Decimal | None:
    """Display-only Jensen alpha as an annual fraction (monthly excess OLS intercept times 12)."""
    with localcontext() as ctx:
        ctx.prec = 50
        if len(fund) < 2 or len(fund) != len(bench) or len(fund) != len(rf):
            return None
        rates = [monthly_rate(rate) for rate in rf]
        if any(rate is None for rate in rates):
            return None
        monthly_rf = [rate for rate in rates if rate is not None]
        f = [value - rate for value, rate in zip(fund, monthly_rf)]
        b = [value - rate for value, rate in zip(bench, monthly_rf)]
        covariance, _, bv = _moments(f, b)
        if bv == 0:
            return None
        return (sum(f, Decimal(0)) / Decimal(len(f))
                - covariance / bv * sum(b, Decimal(0)) / Decimal(len(b))) * Decimal(12)


def beta(fund: Sequence[Decimal], bench: Sequence[Decimal]) -> Decimal | None:
    """Plain OLS slope on raw return fractions.

    Constant rf gives the same excess-return slope; varying rf can differ slightly.
    """
    with localcontext() as ctx:
        ctx.prec = 50
        if len(fund) < 2 or len(fund) != len(bench):
            return None
        covariance, _, bv = _moments(fund, bench)
        return covariance / bv if bv != 0 else None


def r_squared(fund: Sequence[Decimal], bench: Sequence[Decimal]) -> Decimal | None:
    """OLS goodness of fit, a plain ratio from zero to one, on raw return fractions.

    Constant rf gives the same excess-return fit; varying rf can differ slightly.
    """
    with localcontext() as ctx:
        ctx.prec = 50
        if len(fund) < 2 or len(fund) != len(bench):
            return None
        covariance, fv, bv = _moments(fund, bench)
        return covariance ** 2 / (fv * bv) if fv != 0 and bv != 0 else None


def max_drawdown(prices: Sequence[tuple[date, Decimal]]) -> Decimal:
    """Worst running-peak decline in percent points, zero or negative; input prices retain their units."""
    with localcontext() as ctx:
        ctx.prec = 50
        if not prices:
            return Decimal(0)
        peak, worst = prices[0][1], Decimal(0)
        for _, value in prices:
            if value > peak:
                peak = value
            if peak > 0:
                worst = min(worst, (value / peak - Decimal(1)) * Decimal(100))
        return worst


def percentile_average_rank(values: Sequence[Decimal], x: Decimal) -> Decimal | None:
    """Average-rank percentile from zero to 100; rank one is worst, input units are arbitrary."""
    with localcontext() as ctx:
        ctx.prec = 50
        if len(values) < 2:
            return None
        if x not in values:
            raise ValueError("x must belong to the peer set")
        below = sum(value < x for value in values)
        ties = sum(value == x for value in values)
        rank = Decimal(below) + (Decimal(ties) + Decimal(1)) / Decimal(2)
        return (rank - Decimal(1)) / Decimal(len(values) - 1) * Decimal(100)


def pe_score(rel_pe: Decimal | None, *, safe: Decimal = PE_SAFE, zero: Decimal = PE_ZERO) -> Decimal | None:
    """Valuation penalty score from zero to 100 from a plain relative P/E ratio."""
    with localcontext() as ctx:
        ctx.prec = 50
        if rel_pe is None:
            return None
        if rel_pe <= safe:
            return Decimal(100)
        if rel_pe >= zero:
            return Decimal(0)
        return Decimal(100) * (zero - rel_pe) / (zero - safe)
