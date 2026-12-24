"""LT-2: old and new calculator on every case. Run from backend/ with PYTHONPATH=.;tests"""
import random, sys, time
from datetime import date, timedelta
from decimal import Decimal as D
from app.services.analytics.xirr import xirr as old
from app.services.analytics.xirr_fast import xirr_fast
from tests.services.analytics.test_xirr_fast import _random_cash_flows
from tests.services.analytics.xirr_reference.fixtures import FIXTURES
import tests.services.analytics.test_xirr_steep_declines as steep
def new(flows):
    days = {}
    for d, a in flows: days[d] = days.get(d, D(0)) + a
    return xirr_fast(list(days.items()) if len(days) >= 2 else flows)
cases = [(f"ref{i}", list(f.flows)) for i, f in enumerate(FIXTURES)] + [(f"r500_{i}", c) for i, c in enumerate(_random_cash_flows())]
rng = random.Random(11); cases += [(f"steep{i}", steep._realistic_shape(rng)[1]) for i in range(150)]
r = random.Random(20261223); t0 = date(2016, 1, 4)
for i in range(200):
    n = 2 + int(r.random() ** 3 * (1798 if i % 10 == 0 else 200)); f = [(t0 + timedelta(days=int(r.random() * 520) * 7), D(-int(500 + r.random() * 9000)) if r.random() > .12 else D(int(200 + r.random() * 4000))) for _ in range(max(1, n - 1))]
    f[0] = (t0, D(-5000)); f.append((date(2026, 12, 22), (-sum(a for _, a in f) * D(str(round(0.7 + r.random() * 1.6, 3)))).quantize(D("0.01")))); cases.append((f"hist{i}", f))
S = date(2024, 1, 1); cases += [("same_day", [(S, D(-5)), (S, D(5))]), ("same_day_gain", [(S, D(-100)), (S, D(110))]), ("in_out_then_value", [(S, D(-5)), (S, D(5)), (date(2025, 1, 1), D(3))]), ("day_zero_first", [(S, D(-9)), (S, D(9)), (S + timedelta(9), D(-100)), (date(2025, 1, 1), D(120))])]
part, of = int(sys.argv[1]), int(sys.argv[2]); worst = D(0); bad = []; shown = 0; to = tn = 0.0
for name, f in cases[part::of]:
    t = time.perf_counter(); a = old(f); to += time.perf_counter() - t; t = time.perf_counter(); b = new(f); tn += time.perf_counter() - t
    if (a is None) != (b is None): bad.append((name, a, b)); continue
    if a is not None:
        d = abs(a - b); worst = max(worst, d)
        if d >= D("1E-9"): bad.append((name, len(f), str(a)[:16], str(b)[:16]))
        shown += round(a * 100, 2) != round(b * 100, 2)
print(f"{len(cases[part::of])} cases, largest difference {worst:.1E}, shown percent differs {shown}, over 9 decimals {len(bad)} {bad[:4]}, old {to:.1f} s, new {tn:.2f} s")
