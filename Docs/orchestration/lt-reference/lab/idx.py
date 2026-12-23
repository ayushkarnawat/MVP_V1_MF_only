# invented index history so the benchmark card has something to draw
import random; from datetime import date,timedelta; from decimal import Decimal as D
import app.main
from app.db.session import SessionLocal
import app.services.analytics.nse_indices_client as nc
M=nc.BenchmarkIndexHistory; print([c.name for c in M.__table__.columns])
from sqlalchemy import text
db=SessionLocal(); db.execute(text('delete from benchmark_index_history')); r=random.Random(3)
names=set()
import app.services.analytics.benchmark as b
for v in vars(b).values():
    if isinstance(v,dict): names|={x for x in v.values() if isinstance(x,str)}|{x for x in v if isinstance(x,str)}
names={n for n in names if n.upper().startswith('NIFTY')}|{'NIFTY 50','NIFTY 500'}; print(sorted(names)[:20])
rows=[]
for n in names:
    for t in nc.BenchmarkReturnType:
        v=D(8000); d=date.today()-timedelta(days=3700)
        while d<date.today():
            if d.weekday()<5: v=v*(D('1.0004')+D(str(round(r.gauss(0,.009),5)))); rows.append(dict(index_name=n,return_type=t,date=d,value=v.quantize(D('0.01'))))
            d+=timedelta(days=1)
import uuid
cols={c.name for c in M.__table__.columns}
for i in range(0,len(rows),5000): db.execute(M.__table__.insert(),rows[i:i+5000])
db.commit(); print('index rows',len(rows))
