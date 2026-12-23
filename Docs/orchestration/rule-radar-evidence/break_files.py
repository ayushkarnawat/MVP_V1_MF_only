"""Evidence for the Rule Radar plan (23 Dec 2026): real jobs run on invented broken files. Not a test yet (fix 8).

Run from backend/ with the backend's Python:  python ../Docs/orchestration/rule-radar-evidence/break_files.py <NAVAll.txt>
In-memory database, stand-in web answers, no live calls. TOLD: exit code, attention word or degraded_parts row.
"""
import sys,os,io,re,asyncio,logging,uuid,contextlib,json,tempfile
sys.path.insert(0,os.getcwd()); sys.stdout.reconfigure(encoding='utf8')
from datetime import date,datetime,timezone
from decimal import Decimal
from types import SimpleNamespace
import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.db.base import Base
import app.models  # noqa
from app.models.reference import Scheme,SchemeAaum,SchemeTer
from app.models.degraded import DegradedPart
from app.models.enums import *
sh=open('../deploy/leapswitch/scripts/run-job.sh',encoding='utf8').read()
pat=''
for m in re.finditer(r"""^ATTENTION_PATTERN=(?:"\$ATTENTION_PATTERN")?'([^']*)'""",sh,re.M): pat+=m[1]
ATT=re.compile(pat); print('attention words loaded:',pat.count('|')+1)
eng=create_engine('sqlite:///:memory:',connect_args={'check_same_thread':False},poolclass=StaticPool); Base.metadata.create_all(eng)
SL=sessionmaker(autoflush=False,bind=eng)
import app.services.admin.degraded as dg; dg.SessionLocal=SL
H={'fn':None}; _init=httpx.AsyncClient.__init__
def init(self,*a,**k): k['transport']=httpx.MockTransport(lambda r:H['fn'](r)); _init(self,*a,**k)
httpx.AsyncClient.__init__=init
def J(d,s=200): return httpx.Response(s,json=d)
def wipe():
    with SL() as db:
        for t in reversed(Base.metadata.sorted_tables): db.execute(t.delete())
        db.commit()
def run(label,fn,after=lambda db:''):
    buf=io.StringIO(); hd=logging.StreamHandler(buf); root=logging.getLogger(); root.handlers=[hd]; root.setLevel(logging.INFO); dg._last_written.clear()
    code=0
    with contextlib.redirect_stdout(buf),contextlib.redirect_stderr(buf):
        try: r=fn(); code=r if isinstance(r,int) else 0
        except SystemExit as e: code=e.code or 0
        except BaseException as e: code=1; buf.write('\nCRASH '+type(e).__name__+': '+str(e)[:100])
    out=buf.getvalue(); hit=[l for l in out.splitlines() if ATT.search(l)]
    with SL() as db: d=[(x.feature,x.kind) for x in db.query(DegradedPart)]; extra=after(db)
    told = bool(code) or bool(hit) or bool(d)
    last=[l for l in out.splitlines() if l.strip() and 'HTTP Request' not in l][-1:] 
    print(f"{'TOLD  ' if told else 'SILENT'} | {label} | exit={code} words={len(hit)} degraded={d} | {extra} | {(last or [''])[0][:150]}",file=sys.__stdout__)
def sch(db,code='100001',cat='Equity Scheme - Flexi Cap Fund',**k):
    s=Scheme(id=uuid.uuid4(),amfi_code=code,isin='INF'+code,name='Test Fund - Direct Plan - Growth',base_name='Test Fund',amc_name='Test AMC',sebi_category=cat,plan_name_variant=PlanNameVariant.DIRECT,**k); db.add(s); db.commit(); return s
# ---- AAUM
from scripts.jobs import refresh_aaum_quarterly as A; A.SessionLocal=SL
def aaum(years='[1]{financial_year:string,id:int}\nApril 2026 - March 2027,1',per=None,rows=None,st=200):
    per=per if per is not None else {'financial_year':'x','periods':[{'id':1,'period':'October - December 2026'}]}
    rows=rows if rows is not None else [{'AMFI_Code':'100001','AverageAumForTheMonth':{'ExcludingFundOfFundsDomesticButIncludingFundOfFundsOverseas':12.5}}]
    def h(r):
        q=r.url.params
        return J({'data':rows},st) if 'periodId' in q else J({'data':per},st) if 'fyId' in q else J({'data':years},st)
    return h
n=lambda db: 'rows saved=%d'%db.query(SchemeAaum).count()
for l,h in [('AAUM good file',aaum()),('AAUM AMFI_Code renamed',aaum(rows=[{'AMFICode':'100001','AverageAumForTheMonth':{}}])),
  ('AAUM value field renamed',aaum(rows=[{'AMFI_Code':'100001','AverageAum':{}}])),('AAUM quarter label reworded',aaum(per={'periods':[{'id':1,'period':'Q3 FY 2026-27'}]})),
  ('AAUM site answers 503',aaum(st=503)),('AAUM years list now JSON objects w/o id order',aaum(years=[]))]:
    wipe(); 
    with SL() as db: sch(db)
    H['fn']=h; run(l,A.main,n)
# ---- TER
from app.services.analytics import amfi_ter_client as T; from scripts.jobs import refresh_ter_daily as TJ; TJ.SessionLocal=SL
class Store:
    def load(s,m): return {}
    def save(s,*a): pass
    def incomplete_days(s,m,i): return 1 if i else 0
T.TerPageStore=Store
async def _s(x): pass
T._sleep=_s
base={'NSDLSchemeCode':'S1','Scheme_Name':'Test Fund','TER_Date':'2026-12-20T00:00:00.000Z','R_TER':'1.5','D_TER':'0.6'}
def ter(rows,months=[{'MonthNumber':'12-2026'}],ms=200,wrap=lambda x:{'data':x,'meta':{'pageCount':1}}):
    return lambda r: J(wrap(rows)) if 'Month' in r.url.params else J(months,ms)
def ren(d,a,b): d=dict(d); d[b]=d.pop(a); return d
def tv(db): return 'saved ratio now='+str([str(x.ter_value) for x in db.query(SchemeTer)])
for l,h in [('TER good file',ter([base])),('TER direct-plan column renamed',ter([ren(base,'D_TER','D_TotalTER')])),('TER direct-plan column emptied',ter([{**base,'D_TER':''}])),
  ('TER scheme-code column renamed',ter([ren(base,'NSDLSchemeCode','SchemeCode')])),('TER date format changed',ter([{**base,'TER_Date':'20/12/2026'}])),('TER empty month list',ter([base],months=[])),('TER month list answers 500',ter([base],ms=500)),
  ('TER month label renamed',ter([base],months=[{'Month':'12-2026'}])),('TER envelope renamed',ter([base],wrap=lambda x:{'rows':x}))]:
    wipe()
    with SL() as db:
        s=sch(db); s.ter_scheme_code='S1'; s.ter_link_source='exact_name'; db.add(SchemeTer(scheme_id=s.id,reference_period=date(2026,12,1),ter_value=Decimal('0.6'))); db.commit()
    H['fn']=h; run(l,lambda:TJ.main([]),tv)
# ---- directory
import app.services.contacts.directory_builder as D; from scripts.jobs import directory_builder_monthly as DJ; DJ.SessionLocal=SL; D.REQUEST_GAP_SECONDS=0
g=open('tests/fixtures/contacts/irdai_gros.html',encoding='utf8').read()
from app.models.contacts import IntermediaryRegister
form='<form action="amfiMembers.aspx"><select name="%s"><option value="1">Alpha</option></select>%s</form>'
st=''.join(f'<input name="{x}" value="v">' for x in ('__VIEWSTATE','__VIEWSTATEGENERATOR','__EVENTVALIDATION'))
am=open('tests/fixtures/contacts/amfi_member_alpha.html',encoding='utf8').read()
nm=re.search(r'Alpha[^<]*',am)[0].strip()
def dr(irdai,getf): return lambda r: httpx.Response(200,text=irdai) if 'irdai' in r.url.host else httpx.Response(200,text=am if r.method=='POST' else getf)
goodf=(form%(D._DROPDOWN,st)).replace('Alpha',nm)
def seedrta():
    from sqlalchemy import inspect
    with SL() as db:
        kw={}
        for c in IntermediaryRegister.__table__.columns:
            if c.name in('kind',):kw[c.name]='rta'
            elif not c.nullable and c.default is None and not (c.primary_key and str(c.type).startswith('INT')):
                t=c.type.python_type; kw[c.name]={str:'x',int:1,bool:True,date:date(2026,1,1),datetime:datetime(2026,1,1,tzinfo=timezone.utc)}.get(t,uuid.uuid4() if t is uuid.UUID else 'x')
        db.add(IntermediaryRegister(**kw)); db.commit()
for l,h in [('Directory good pages',dr(g,goodf)),('Directory IRDAI table heading reworded',dr(re.sub(r'(?i)email\s*id of gro','GRO e-mail',re.sub('<!--.*?-->','',g)),goodf)),('Directory AMFI form field renamed',dr(g,goodf.replace('__VIEWSTATEGENERATOR','__VSG'))),('Directory AMFI answers with an empty page',dr(g,'<html></html>'))]:
    wipe(); 
    try: seedrta()
    except Exception as e: print('seed',repr(e)[:200])
    H['fn']=h; run(l,DJ.main)
# ---- SGB
from scripts.jobs import load_sgb_notices as G; G.SessionLocal=SL
def lst(extra): return '<form>'+st+'</form>'+extra
wipe(); H['fn']=lambda r: httpx.Response(200,text='<html>new site</html>'); run('RBI gold-bond listing: form fields gone',lambda:G.main(['--from','2026-12-01','--to','2026-12-20']))
st=''.join(f'<input type="hidden" name="{x}" value="v">' for x in ('__VIEWSTATE','__VIEWSTATEGENERATOR','__EVENTVALIDATION'))
from scripts.jobs import load_sgb_notices as G; G.SessionLocal=SL
from app.models.metals import MetalRateAnchor
for l,b in [('RBI gold-bond listing: link format changed','<a href="/press/123">Sovereign Gold Bond premature redemption price</a>'),('RBI gold-bond listing: title reworded','<a href="BS_PressReleaseDisplay.aspx?prid=123">SGB early exit price</a>')]:
    wipe(); H['fn']=lambda r,b=b: httpx.Response(200,text='<form>'+st+'</form>'+b); run(l,lambda:G.main(['--from','2026-12-01','--to','2026-12-20']))
from scripts.jobs import refresh_market_cap_half_yearly as MJ; import app.services.analytics.amfi_market_cap_client as M; MJ.SessionLocal=SL
o=M.refresh_market_cap
async def rj(db): return await o(db,date(2027,1,2))
MJ.refresh_market_cap=rj; H['fn']=lambda r: httpx.Response(404); wipe(); run('Market cap list, 2 Jan 2027, address not added',MJ.main)
import app.services.analytics.scheme_master as SM; from scripts.jobs import refresh_scheme_master_daily as SJ, classify_funds_daily as CJ; SJ.SessionLocal=SL
from tests.services.analytics.test_scheme_universe import NAVALL_8
SM.MIN_ROWS=1
from app.models.reference import FundClassLog
def nav(txt):
    H['fn']=lambda r: httpx.Response(200,text=txt)
    wipe()
def both():
    SJ.main()
    with SL() as db: return CJ.run(db,today=date(2026,12,23))
cl=lambda db: 'classes='+str([(x.asset_class,x.tax_class,x.source) for x in db.query(FundClassLog)][:3])
big=open(sys.argv[1],encoding='utf8',errors='replace').read()
print(NAVALL_8[:400],file=sys.__stdout__)
heads=re.findall(r'\((.*)\)',NAVALL_8); print(heads,file=sys.__stdout__)
nav(NAVALL_8); run('AMFI fund list good file, then classify',both,cl)
old=re.search(r'Schemes? ?\(([^\n]*)\)',NAVALL_8)
print('heading',old and old[1],file=sys.__stdout__)
nav(NAVALL_8.replace('Equity Scheme - ','Equity Schemes: ').replace('Debt Scheme - ','Debt Schemes: ')); run('AMFI renames category headings, then classify',both,cl)
SM.MIN_ROWS=5000
nav('\n'.join(l+';X' if ';' in l else l for l in big.splitlines()) if False else big.replace(';','|')); run('AMFI fund list changes its separator',SJ.main)
