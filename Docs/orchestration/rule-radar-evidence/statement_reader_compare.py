"""Evidence for the Rule Radar plan (26 Dec 2026): casparser 1.3.0 next to 1.5.0 on invented statements. Not a test.

pip install --no-deps --target <NEW> casparser==1.5.0      (never into the project's own environment)
python statement_reader_compare.py make <EDGE>             two extra statements; needs reportlab and pikepdf
python statement_reader_compare.py parse old.json <EDGE>
PYTHONPATH=<NEW> python statement_reader_compare.py parse new.json <EDGE>
python statement_reader_compare.py compare old.json new.json
"""
import glob, json, os, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SYN = ROOT / "Docs" / "CAS Files" / "synthetic"
sys.path.insert(0, str(ROOT / "backend"))


def one(p):
    from app.services.import_.parser import parse_cas_pdf_bytes, ParseError
    try: r=parse_cas_pdf_bytes(open(p,'rb').read(),'MF@123')
    except ParseError as e: return p,{'error':e.code}
    tx=[[t.folio,t.isin,str(t.txn_date),t.txn_type.value if hasattr(t.txn_type,'value') else str(t.txn_type),t.description,str(t.amount),str(t.units),str(t.nav),str(t.balance)] for t in r.transactions]
    sc=[{k:str(v) for k,v in vars(x).items() if k not in('facts',)} for x in r.schemes]
    raw=json.loads(r.raw_json) if isinstance(r.raw_json,str) else r.raw_json
    names=sum(1 for f in raw['folios'] if f.get('name'))
    return p,{'tx':tx,'sc':sc,'warn':list(r.parse_warnings),'names_in_raw':names}


def make(folder):
    sys.path.insert(0, str(SYN))
    from cas_builder import AmcBlock, CASBuilder, Folio, Scheme, Txn, encrypt_pdf
    from layouts import KfinBuilder
    os.makedirs(folder, exist_ok=True)
    def mk(cls,style,out):
        A=Folio("1234567 / 11","AAAPA1111A","ASHA RAO TEST",schemes=[
         Scheme("PP001ZG","Parag Parikh Flexi Cap Fund - Direct Plan Growth","INF879O01027",style,txns=[
          Txn("05-Jan-2026","Purchase","10,000.00","100.000","100.0000","100.000"),
          Txn("06-Feb-2026","Bonus Units Allotted","0.00","50.000","0.0000","150.000"),
          Txn("10-Mar-2026","***Registration of Nominee***","",None,None,"150.000"),
          Txn("12-Apr-2026","Transmission of Units - In","12,000.00","100.000","120.0000","250.000"),
          Txn("12-May-2026","Systematic Investment Purchase - ","1,200.00","10.000","120.0000","260.000"),
         ],close_bal="260.000",nav="120.0000",valuation="31,200.00",cost="23,200.00"),
         Scheme("H02T","HDFC Flexi Cap Fund - Direct Plan - Growth Option","INF179K01UT0",style,txns=[
          Txn("05-Jan-2026","Purchase","20,000.00","10.000","2,000.0000","10.000"),
          Txn("12-Apr-2026","Transmission of Units - Out","(21,000.00)","(10.000)","2,100.0000","0.000"),
         ],close_bal="0.000",nav="2,100.0000",valuation="0.00",cost="0.00"),
         Scheme("P8042","ICICI Prudential Bluechip Fund - Direct Plan - Growth","INF109K016L0",style,txns=[
          Txn("12-Apr-2026","Transmission In","",'40.000',None,"40.000"),
         ],close_bal="40.000",nav="110.0000",valuation="4,400.00",cost="4,000.00")])
        raw=cls().build(statement_from="01-Jan-2026",statement_to="30-Sep-2026",investor_name="ASHA RAO TEST",investor_email="asha@example.com",investor_address=["1 Test Road","Pune 411001"],investor_mobile="+910000000000",amc_blocks=[AmcBlock("PPFAS Mutual Fund",[A])],portfolio_summary=[("PPFAS Mutual Fund",27200.0,35600.0)])
        encrypt_pdf(raw,"MF@123",out)
    mk(CASBuilder, "cams_inline", folder + "/edge_cams.pdf")
    mk(KfinBuilder, "kfintech", folder + "/edge_kfin.pdf")


def compare(old, new, limit=20):
    a, b = [json.load(open(p)) for p in (old, new)]
    c=Counter(); sh=0; names=0
    for p in a:
        x,y=a[p],b[p]; n=os.path.basename(p)
        if y.get('names_in_raw'): names+=1
        if 'error' in x or 'error' in y: c['error same' if x.get('error')==y.get('error') else 'ERROR DIFF']+=1; print(n,x.get('error'),y.get('error')); continue
        d=[k for k in('tx','sc','warn') if x[k]!=y[k]]
        c['same' if not d else 'diff:'+','.join(d)]+=1
        if d and sh<limit :
            sh+=1; print('##',n,len(x['tx']),len(y['tx']))
            for k in d:
                sx={json.dumps(i) for i in x[k]}; sy={json.dumps(i) for i in y[k]}
                for t in sorted(sx-sy)[:4]: print('  -',t[:260])
                for t in sorted(sy-sx)[:4]: print('  +',t[:260])
    print(c,'files whose saved copy now holds a folio name:',names, 'before:',sum(1 for p in a if a[p].get('names_in_raw')))


if __name__ == "__main__":
    mode, args = sys.argv[1], sys.argv[2:]
    if mode == "make":
        make(args[0])
    elif mode == "compare":
        compare(*args)
    else:
        files = sorted(glob.glob(str(SYN / "pdfs" / "**" / "*.pdf"), recursive=True))
        files += [f for d in args[1:] for f in sorted(glob.glob(d + "/*.pdf"))]
        with ProcessPoolExecutor(3) as ex:
            json.dump(dict(ex.map(one, files)), open(args[0], "w"))
