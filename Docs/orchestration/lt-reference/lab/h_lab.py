"""Test round: one app, each server fix behind a switch. LAB="1,2,4,5,6" turns them on."""
import os, sys
import h_off                                   # outside sites are off
import app.services.dashboard.nav as nav
nav.MFAPI_BASE = "http://127.0.0.1:55480"
from app.main import app as application
import app.services.analytics.recompute        # so that every caller is loaded before the switches below
import app.services.dashboard.holdings as h
import app.services.analytics.xirr as ax
from app.services.analytics.xirr_fast import xirr_fast
import app.services.analytics.nse_indices_client as nc

ON = set(filter(None, os.environ.get("LAB", "").split(",")))
MODS = [m for n, m in list(sys.modules.items()) if n.startswith("app.") and m is not None]


def swap(name, old, new, skip=()):
    for m in MODS:
        if m not in skip and getattr(m, name, None) is old:
            setattr(m, name, new)


if "1" in ON:                                  # final rule: a saved price is good enough, a missing one is downloaded
    real, real_navs = h.compute_holdings, nav.get_navs_on_or_before
    async def saved(db, ids, **k):
        k.setdefault("allow_stale_today", True); return await real(db, ids, **k)
    async def saved_navs(db, pairs, **k):
        k.setdefault("allow_stale_today", True); return await real_navs(db, pairs, **k)
    swap("compute_holdings", real, saved, (h, sys.modules["app.api.imports"]))
    import app.services.dashboard.distributor_comparison as dc
    dc.get_navs_on_or_before = saved_navs
if "2" in ON:
    slow = ax.xirr
    def one_xirr(flows, guess=None):
        days = {}
        for d, a in flows: days[d] = days.get(d, 0) + a
        return xirr_fast(sorted(days.items()) if len(days) >= 2 else flows)
    swap("xirr", slow, one_xirr)
    swap("xirr_fast", xirr_fast, one_xirr, (sys.modules["app.services.analytics.xirr_fast"],))
if "4" in ON:
    import bisect
    orig = nc.get_index_level_on_or_before; MEM = {}
    def bulk(d, index, on, *, return_type=nc.BenchmarkReturnType.PRICE):
        k = (index, return_type)
        if k not in MEM:
            B = nc.BenchmarkIndexHistory
            q = d.query(B.date, B.value).filter_by(index_name=index, return_type=return_type).order_by(B.date).all()
            MEM[k] = ([x for x, _ in q], [v for _, v in q])
        ds, vs = MEM[k]; p = bisect.bisect_right(ds, on) - 1
        return (vs[p], ds[p]) if p >= 0 else None
    swap("get_index_level_on_or_before", orig, bulk)


@application.get("/lab/cold")
def cold():
    h._holdings_cache.clear(); return "ok"


if "7" in ON:                                  # compressed replies, as Caddy would send them
    from starlette.middleware.gzip import GZipMiddleware
    application.add_middleware(GZipMiddleware, minimum_size=500, compresslevel=5)
app = application
