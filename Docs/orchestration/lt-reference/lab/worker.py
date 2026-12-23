# lab stand-in for the background worker: rebuild the family's analytics once
import sys,asyncio,time,logging
kind=sys.argv[1]
if kind=='after': import h_after2
else: import h_oapp
logging.disable(logging.CRITICAL)
from app.db.session import SessionLocal
import app.services.analytics.recompute as r
from app.models.user import HouseholdMember
if kind=='after':
    import app.services.analytics.nse_indices_client as nc, bisect
    orig=nc.get_index_level_on_or_before; C={}
    def bulk(d,index,on,*,return_type=nc.BenchmarkReturnType.PRICE):
        k=(index,return_type)
        if k not in C:
            q=d.query(nc.BenchmarkIndexHistory.date,nc.BenchmarkIndexHistory.value).filter_by(index_name=index,return_type=return_type).order_by(nc.BenchmarkIndexHistory.date).all()
            C[k]=([x for x,_ in q],[v for _,v in q])
        ds,vs=C[k]; p=bisect.bisect_right(ds,on)-1
        return (vs[p],ds[p]) if p>=0 else None
    for m in list(sys.modules.values()):
        if getattr(m,'get_index_level_on_or_before',None) is orig: m.get_index_level_on_or_before=bulk
db=SessionLocal(); u=db.query(HouseholdMember).first().user_id; t=time.perf_counter()
asyncio.run(r.recompute_household_analytics(db,u)); print(kind,f'rebuild {time.perf_counter()-t:.1f} s')
