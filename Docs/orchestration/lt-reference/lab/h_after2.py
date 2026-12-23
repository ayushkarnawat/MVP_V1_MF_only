# lab copy only: the server fixes switched on in every place the plan lists, replies compressed
from h_oafter import app, fast, stored
import sys, app.services.analytics.recompute, app.services.dashboard.synopsis, app.services.dashboard.distributor_comparison as dc
import app.services.dashboard.holdings as h
from h_oafter import real, app as application
import app.services.analytics.xirr as ax
slow=ax.xirr
for n,m in list(sys.modules.items()):
    if n.startswith('app.') and m is not h:
        if getattr(m,'compute_holdings',None) is real: m.compute_holdings=stored
        if getattr(m,'xirr',None) is slow: m.xirr=fast
_fn=dc.get_navs_on_or_before if hasattr(dc,'get_navs_on_or_before') else None
if _fn:
    async def g(db,q,**k): k['allow_stale_today']=True; return await _fn(db,q,**k)
    dc.get_navs_on_or_before=g
from starlette.middleware.gzip import GZipMiddleware
app=application
import os
if os.environ.get('LAB_GZIP')!='0': app.add_middleware(GZipMiddleware, minimum_size=500)
