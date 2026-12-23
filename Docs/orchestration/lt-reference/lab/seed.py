import os, random, uuid, sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
sys.path.insert(0,'.')
from sqlalchemy import create_engine, Index, text
from sqlalchemy.orm import Session as S
import app.main  # all models
from app.db.base import Base
from app.models.user import User, HouseholdMember
from app.models.reference import Scheme, NavHistory
from app.models.folio import Folio
from app.models.imports import Import
from app.models.transaction import Transaction
from app.models.enums import *
from app.models.auth import Session as Sess
from app.services.auth.session import _hash_token
e=create_engine(os.environ['DATABASE_URL'])
for t in Base.metadata.tables.values():
    for ix in list(t.indexes):
        if 'trgm' in (ix.name or ''): t.indexes.discard(ix)
with e.begin() as c: c.execute(text('drop schema public cascade; create schema public'))
Base.metadata.create_all(e)
rng=random.Random(7); today=date.today()
CATS=["Equity Scheme - Large Cap Fund","Equity Scheme - Mid Cap Fund","Equity Scheme - Flexi Cap Fund","Debt Scheme - Liquid Fund","Hybrid Scheme - Balanced Advantage","Equity Scheme - ELSS"]
AMC=['Aravalli','Nilgiri','Konkan','Vindhya','Satpura','Sahyadri','Malabar','Deccan','Coral']
KD=['Large Cap Fund','Mid Cap Fund','Flexi Cap Fund','Liquid Fund','Balanced Advantage Fund','ELSS Tax Saver Fund']
NM=[f'{AMC[k%9]} {KD[k%6]}'+('' if k<18 else ' Series '+'II III IV V'.split()[(k-18)//18]) for k in range(45)]
now=datetime.now(timezone.utc)
with S(e) as db:
    u=User(phone_number='+910000000001',created_at=now,onboarding_completed_at=now); db.add(u); db.flush()
    ms=[]
    for i,n in enumerate(['Asha Rao','Vikram Rao','Meera Rao']):
        m=HouseholdMember(user_id=u.id,name=n,relationship=[Relationship.SELF,Relationship.SPOUSE,Relationship.PARENT][i],created_at=now,is_head=(i==0)); db.add(m); ms.append(m)
    db.flush()
    db.add(Sess(user_id=u.id,session_token_hash=_hash_token('harness-token'),auth_method=AuthIdentityProvider.PHONE_OTP,created_at=now,expires_at=now+timedelta(days=30),last_active_at=now))
    schemes=[]
    for k in range(45):
        s=Scheme(amfi_code=str(900000+k),isin=f'INF000X{k:05d}',name=f'{NM[k]} - Direct Plan - Growth',base_name=NM[k],amc_name=f'{AMC[k%9]} Mutual Fund',sebi_category=CATS[k%6]); db.add(s); schemes.append(s)
    db.flush()
    days=[]; d=today-timedelta(days=3650)
    while d<today:   # newest price = the last business day before today, as on a real morning
        if d.weekday()<5: days.append(d)
        d+=timedelta(days=1)
    rows=[]; navs={}
    PARTIAL=os.environ.get('PARTIAL')=='1'
    for k,s in enumerate(schemes):
        v=D(rng.randint(12,200)); p={}
        for d in days:
            v=(v*(D('1.0004')+D(str(round(rng.gauss(0,0.008),5))))).quantize(D('0.0001')); p[d]=v
        navs[s.id]=p
        rows+= [dict(scheme_id=s.id,date=d,nav=n) for d,n in p.items() if not (PARTIAL and k==44 and d<today-timedelta(days=700))]
    for i in range(0,len(rows),5000): db.execute(NavHistory.__table__.insert(),rows[i:i+5000])
    nt=0
    for mi,(m,fs) in enumerate(zip(ms,[schemes[:42]+schemes[44:],schemes[10:25],schemes[30:40]])):
        im=Import(household_member_id=m.id,status=ImportStatus.CONFIRMED,uploaded_at=now,confirmed_at=now); db.add(im); db.flush()
        for j,s in enumerate(fs):
            f=Folio(household_member_id=m.id,scheme_id=s.id,folio_number=f'{mi}{j:04d}',plan_type=PlanType.DIRECT); db.add(f); db.flush()
            start=rng.randint(0,1500); units=D(0); step=21 if j%2==0 else 130
            for q,idx in enumerate(range(start,len(days),step)):
                dd=days[idx]; n=navs[s.id][dd]; a=D(5000); un=(a/n).quantize(D('0.001'))
                if q and q%25==0 and units>un*3:
                    un=(units/4).quantize(D('0.001')); db.add(Transaction(folio_id=f.id,import_id=im.id,type=TransactionType.REDEMPTION,date=dd,amount=(un*n).quantize(D('0.01')),units=un,nav=n)); units-=un
                else:
                    db.add(Transaction(folio_id=f.id,import_id=im.id,type=TransactionType.PURCHASE_SIP if step==21 else TransactionType.PURCHASE,date=dd,amount=a,units=un,nav=n)); units+=un
                nt+=1
    db.commit(); print('nav rows',len(rows),'txns',nt,'members',[str(m.id) for m in ms])
with e.connect().execution_options(isolation_level='AUTOCOMMIT') as c: c.execute(text('analyze'))
