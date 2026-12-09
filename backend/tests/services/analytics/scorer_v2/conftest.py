from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest

from app.services.analytics.scorer_v2.universe import PeerGroup, SchemeRef


@dataclass
class Bundle:
    month_ends: list[date]
    nav: dict[UUID, list[Decimal | None]]
    bench: list[Decimal | None]
    rf_annual: Decimal | None
    pe_fund_3m: dict[UUID, Decimal | None]
    pe_bench_3m: Decimal | None
    ter: dict[UUID, Decimal | None]
    rf_annual_provisional: Decimal | None = Decimal('.06')


@pytest.fixture
def sample():
    dates = []
    for i in range(85):
        year, month = divmod(2019 * 12 + 10 + i, 12)
        dates.append(date(year, month + 1, monthrange(year, month + 1)[1]))
    bench = [Decimal(100)]
    nav = {}
    for i in range(84):
        bench.append(bench[-1] * (Decimal('0.97') if i % 3 == 0 else Decimal('1.025')))
    refs = [SchemeRef(UUID(int=i + 1), str(100001 + i), 'DIRECT', 85) for i in range(10)]
    for j, ref in enumerate(refs):
        prices = [Decimal(100)]
        for i in range(84):
            rate = (Decimal('-0.025') if i % 3 == 0 else Decimal('0.026')) + Decimal(j) / Decimal(10000)
            prices.append(prices[-1] * (1 + rate))
        nav[ref.scheme_id] = prices
    group = PeerGroup('Equity Scheme - Large Cap Fund', 'DIRECT', refs, [], 'none', {})
    bundle = Bundle(dates, nav, bench, Decimal('0.06'),
                    {r.scheme_id: Decimal(20) for r in refs}, Decimal(20),
                    {r.scheme_id: Decimal(1) + Decimal(i) / 10 for i, r in enumerate(refs)})
    return group, bundle, dates[-1]
