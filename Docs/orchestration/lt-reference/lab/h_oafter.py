import h_off
import app.services.dashboard.nav as nav
nav.MFAPI_BASE='http://127.0.0.1:55480'
from decimal import Decimal as D
from app.services.analytics.xirr_fast import xirr_fast
import app.services.dashboard.xirr as dx
def fast(f):
    o={}
    for d,a in f: o[d]=o.get(d,D(0))+a
    return xirr_fast([(d,a) for d,a in o.items() if a])
dx.xirr=fast
import app.services.dashboard.holdings as h, app.services.dashboard.aggregate as ag, app.services.dashboard.allocation as al, app.api.dashboard as ad
real=h.compute_holdings
async def stored(db,ids,**k):
    k.update(allow_stale_today=True,stored_only=True); return await real(db,ids,**k)
ag.compute_holdings=al.compute_holdings=ad.compute_holdings=stored
from app.main import app
