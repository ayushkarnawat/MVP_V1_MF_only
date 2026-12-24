"""Deterministic, invented inputs; saved answers predate the LT-2 solver switch."""

import random
from datetime import date, timedelta
from decimal import Decimal
from collections.abc import Iterator

from .xirr_reference.fixtures import FIXTURES


def _random_cash_flows() -> list[list[tuple[date, Decimal]]]:
    rng = random.Random(20261026)
    origin = date(2014, 1, 1)
    cases = []
    for _ in range(500):
        count = rng.randint(2, 80)
        span_days = rng.randint(365, 12 * 365)
        dates = [
            origin,
            *[
                origin + timedelta(days=rng.randint(0, span_days))
                for _ in range(count - 2)
            ],
            origin + timedelta(days=span_days),
        ]
        if count > 2 and rng.randrange(4) == 0:
            dates[rng.randrange(1, count)] = dates[0]
        first_outflow = Decimal(rng.randint(60_000_000, 70_000_000)) / Decimal(100)
        intermediate = [
            Decimal(rng.randint(10_000, 250_000)) / Decimal(100)
            for _ in range(count - 2)
        ]
        signed_intermediate = [
            amount if rng.randrange(2) else -amount
            for amount in intermediate
        ]
        net_outflow = first_outflow - sum(signed_intermediate, Decimal(0))
        growth_basis_points = Decimal(rng.randint(105, 120)) / Decimal(100)
        terminal_inflow = (net_outflow * growth_basis_points).quantize(Decimal("0.01"))
        signed = [-first_outflow, *signed_intermediate, terminal_inflow]
        cases.append(list(zip(dates, signed)))
    return cases


def _realistic_shape(rng):
    """Flows built backwards from a chosen annualised rate g, so g is the known root: an opening value, up
    to six purchases or redemptions inside the period, and the terminal value that makes NPV(g) = 0."""
    opening = Decimal(rng.randint(100_000, 5_000_000))
    start = date(2025, 9, 30)
    period_days = rng.choice([365, 390, 1095])
    rate = Decimal(rng.randint(-95, 200)) / Decimal(100)
    flows = [(start, -opening)]
    for _ in range(rng.randint(0, 6)):
        amount = Decimal(rng.randint(1_000, int(opening) // 5))
        flows.append(
            (start + timedelta(days=rng.randint(1, period_days - 1)), -amount if rng.randrange(2) else amount)
        )
    end = start + timedelta(days=period_days)
    present = sum(
        (amount / (Decimal(1) + rate) ** (Decimal((day - start).days) / Decimal(365)) for day, amount in flows),
        Decimal(0),
    )
    terminal = -present * (Decimal(1) + rate) ** (Decimal(period_days) / Decimal(365))
    if terminal <= 0:
        return None
    return rate, [*flows, (end, terminal.quantize(Decimal("0.01")))]



def performance_flows(count: int = 1800) -> list[tuple[date, Decimal]]:
    start = date(2017, 1, 1)
    return [
        (start + timedelta(days=(position // 30) * 30), Decimal("-1000"))
        for position in range(count - 1)
    ] + [(start + timedelta(days=5 * 365), Decimal("2200000"))]


def all_cases() -> Iterator[tuple[str, list[tuple[date, Decimal]]]]:
    for fixture in FIXTURES:
        yield fixture.name, fixture.flows
    start, end = date(2025, 1, 1), date(2026, 1, 1)
    for terminal in ("50000", "45000", "40000", "30000", "5000"):
        yield f"steep_{terminal}", [(start, Decimal("-100000")), (end, Decimal(terminal))]
    rng = random.Random(20261027)
    checked = 0
    while checked < 250:
        shape = _realistic_shape(rng)
        if shape is not None:
            yield f"steep_shape_{checked}", shape[1]
            checked += 1
    for position, flows in enumerate(_random_cash_flows()):
        yield f"random_500_{position}", flows
    rng = random.Random(20261223)
    origin = date(2014, 1, 1)
    for position in range(200):
        count = 2 + int(rng.random() * 1799)
        span = 365 + int(rng.random() * (11 * 365))
        opening = Decimal(100000000 + int(rng.random() * 100000000)) / 100
        flows = [(origin, -opening)]
        for _ in range(count - 2):
            day = origin + timedelta(days=int(rng.random() * span))
            amount = Decimal(int(rng.random() * 20001) - 10000) / 100
            flows.append((day, amount))
        net = -sum((amount for _, amount in flows), Decimal(0))
        growth = Decimal(105 + int(rng.random() * 16)) / 100
        flows.append((origin + timedelta(days=span), (net * growth).quantize(Decimal("0.01"))))
        yield f"history_200_{position}", flows
    yield "same_day_pair", [(start, Decimal("-5")), (start, Decimal("5"))]
    yield "performance_1800", performance_flows()
    yield "performance_600", [
        (date(2017, 1, 1) + timedelta(days=position * 5), Decimal("-1000"))
        for position in range(599)
    ] + [(date(2017, 1, 1) + timedelta(days=9 * 365), Decimal("1000000"))]
    extras = [
        [(end, Decimal("-100"))],
        [(start, Decimal("-100")), (end, Decimal("-50"))],
        [(start, Decimal("100")), (end, Decimal("50"))],
        [(end, Decimal("-100")), (end, Decimal("110"))],
        [(date(2023, 1, 1), Decimal("-100000")), (end, Decimal("0.01"))],
        [(start, Decimal("-100")), (end, Decimal("10000"))],
        [(start, Decimal("-100")), (end, Decimal("110"))],
        [(date(2024, 1, 1), Decimal("-100")), (date(2025, 12, 31), Decimal("121"))],
    ]
    for position, flows in enumerate(extras):
        yield f"original_edge_{position}", flows
    portfolio = [
        (date(2025, 9, 30), Decimal("-100000")),
        (date(2026, 1, 15), Decimal("-10000")),
        (date(2026, 6, 10), Decimal("5000")),
    ]
    yield "window_portfolio", [*portfolio, (date(2026, 10, 24), Decimal("130000"))]
    units = Decimal("100000") / 100 + Decimal("10000") / 110 - Decimal("5000") / 120
    yield "window_index", [*portfolio, (date(2026, 10, 24), units * 150)]
    fund = [
        (date(2023, 9, 30), Decimal("-100")),
        (date(2024, 4, 15), Decimal("-30")),
        (date(2025, 7, 1), Decimal("10")),
    ]
    yield "window_fund", [*fund, (date(2026, 10, 24), Decimal("150"))]
    units = Decimal("100") / 100 + Decimal("30") / 120 - Decimal("10") / 130
    yield "window_fund_index", [*fund, (date(2026, 10, 24), units * 150)]
    origin = date(2020, 1, 1)
    yield "window_golden", [
        (origin + timedelta(days=365 * year), Decimal(amount))
        for year, amount in enumerate(("-100", "-110", "-121", "133.10"))
    ] + [(origin + timedelta(days=365 * 5), Decimal("322.102"))]

