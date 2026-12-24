import sys,random,importlib.util; sys.path.insert(0,'.')
from collections import Counter; from datetime import date,timedelta as td; from decimal import Decimal as D; from types import SimpleNamespace as N
from app.models.enums import TransactionType as T
import app.services.dashboard.sip as new
sp=importlib.util.spec_from_file_location('c',sys.argv[1]); old=importlib.util.module_from_spec(sp); sys.modules['c']=old; sp.loader.exec_module(old)
A=new._add_months_clamped
R=random.Random(int(sys.argv[5]) if len(sys.argv)>5 else 7)
def one(kind):
    """returns payments [(date,amount)], every, amount-at(date)"""
    every=3 if R.random()<.12 else 1; amt=R.choice([1000,2000,3000,5000,10000]); day=R.randint(1,28); start=date(2025,R.randint(1,12),day)
    pays=[]; n=0; stop=R.choice([None,None,None,R.randint(1,14)]); step=R.random()<.3; move=R.random()<.12; skip=R.random()<.2; late=R.random()<.12; reg=R.random()<.15
    d=start; mv=R.randint(2,12); newday=R.randint(1,28); lt=R.randint(2,14); sk=R.randint(2,14)
    if reg: pays.append((start-td(days=R.randint(22,40)),amt))
    while d<date(2027,1,1) and (stop is None or n<stop):
        a=int(amt*1.1) if step and n>=(12//every) else amt
        p=d+td(days=R.choice([0,0,0,1,2,3]))
        if late and n==lt: p=d+td(days=R.randint(8,14))
        if not(skip and n==sk): pays.append((p,a))
        n+=1; base=A(start,n*every)
        if move and n>=mv: base=base.replace(day=newday)
        d=base
    return dict(pays=pays,every=every,tags=[k for k,v in dict(q=every==3,stop=stop,step=step,move=move,skip=skip,late=late,reg=reg).items() if v])
res={k:Counter() for k in('base','codex','new')}; bad=Counter(); ex=[]; tagn=Counter()
def base_active(tx,as_of): return sorted(float(s.amount) for s in new.sip_series(tx) for _ in range(s.parallel) if new.missed_instalments(s.last_date,as_of)<=3)
for i in range(4000):
    k=R.choice([1,1,1,2,2,3]); sips=[one(0) for _ in range(k)]
    as_of=date(2026,1,1)+td(days=R.randint(0,360))
    tx=[N(type=T.PURCHASE_SIP,date=d,amount=D(a),units=D(1)) for s in sips for d,a in s['pays'] if d<=as_of]
    if not tx: continue
    truth=[]
    for s in sips:
        p=sorted(x for x in s['pays'] if x[0]<=as_of)
        if not p: continue
        if A(p[-1][0],3*s['every'])+td(days=7)>as_of: truth.append(float(p[-1][1]))
    truth.sort()
    got=dict(base=base_active(tx,as_of),codex=sorted(float(s.amount) for s in old.sip_streams(tx,*([as_of] if len(sys.argv)>4 else [])) for _ in range(s.per_month) if not old.is_stopped(s,D(1),as_of)),new=sorted(float(s.amount) for s in new.sip_streams(tx,as_of) for _ in range(s.per_month) if not new.is_stopped(s,D(1),as_of)))
    for m,g in got.items():
        res[m]['ok' if g==truth else 'too few' if sum(g)<sum(truth) else 'too many']+=1
    tg=tuple(sorted({t for s in sips for t in s['tags']})); 
    if got['new']!=truth:
        bad[('few' if sum(got['new'])<sum(truth) else 'many',k)]+=1
        for t in tg: tagn[t]+=1
        if len(ex)<int(sys.argv[2]) and k==2: ex.append((as_of,truth,got['new'],got['base'],[(s['tags'],[(str(d)[2:],a) for d,a in sorted(s['pays']) if d<=as_of][-7:]) for s in sips]))
for m,c in res.items(): print(m,dict(c),'%.1f%% right'%(100*c['ok']/sum(c.values())))
print(bad,tagn)
for e in ex: print(e)
