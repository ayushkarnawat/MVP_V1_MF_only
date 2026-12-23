import json, os, time, uuid
from pathlib import Path
from api.import_helpers import _authed_headers_and_member, PAN_DISCLAIMER_VERSION, _test_db
R=Path.home()/"sip-lab/Docs/CAS Files/synthetic/pdfs"
def test_big(client, monkeypatch):
    from sqlalchemy.orm import sessionmaker
    from app.services.dashboard import snapshots
    import app.api.imports as ia
    with _test_db() as db:
        sm=sessionmaker(bind=db.get_bind()); monkeypatch.setattr(snapshots,"SessionLocal",sm); monkeypatch.setattr(ia,"SessionLocal",sm)
    f=os.environ["F"]; names=json.load(open(R.parent/"truth.json"))[f]["investor"]
    fp=next(R.rglob(f)); h,mid=_authed_headers_and_member(client,"+919811122299",name=names)
    p=client.post("/imports/parse",files={"file":(f,open(fp,"rb").read(),"application/pdf")},data={"password":"MF@123","household_member_id":mid,"pan_disclaimer_version":PAN_DISCLAIMER_VERSION},headers=h); assert p.status_code==200,p.text[:300]
    p=p.json(); by={}
    for s in p["schemes"]:
        if s["match_status"]!="confirmed" and s["suggested_amfi_code"]: by.setdefault(s.get("person_key"),[]).append({"temp_id":s["temp_id"],"amfi_code":s["suggested_amfi_code"]})
    c=client.post("/imports/confirm",json={"session_id":p["session_id"],"people":[{"person_key":x["person_key"],"scheme_confirmations":by.get(x["person_key"],[]),**({"name":"Typed Name"} if x.get("needs_name") else {})} for x in p["people"]]},headers=h); assert c.status_code==200,c.text[:300]
    from app.services.dashboard.sip import compute_active_sips
    from app.models.user import HouseholdMember
    from app.models.transaction import Transaction
    db=_test_db(); ids=[m.id for m in db.query(HouseholdMember)]
    ts=[]
    for _ in range(3):
        db.expire_all(); t=time.perf_counter(); rows=compute_active_sips(db,ids,include_stopped=True); ts.append(time.perf_counter()-t)
    a=[r for r in rows if r.status=="active"]; s=[r for r in rows if r.status=="stopped"]
    from decimal import Decimal as D
    print("RES",os.environ["TAG"],f,"txns",db.query(Transaction).count(),"active",sum(r.series_count for r in a),"stopped",len(s),"total",sum(D(r.sip_amount)*r.series_count for r in a),"ms",round(min(ts)*1000))
    if os.environ.get("V"):
        for r in rows: print("   ",r.status,r.scheme_name[:28],r.sip_amount,r.series_count,r.sip_date)
