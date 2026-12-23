import json, os, sys
from pathlib import Path
from api.import_helpers import _authed_headers_and_member, PAN_DISCLAIMER_VERSION, _test_db
import pytest
P=Path.home()/"sip-lab/pdfs"; IDX=json.load(open(P/"idx.json"))
sel=[n for i,n in enumerate(IDX) if i%int(os.environ.get("N","1"))==int(os.environ.get("K","0"))]
@pytest.mark.parametrize("name",sel)
def test_case(client, monkeypatch, name):
    from sqlalchemy.orm import sessionmaker
    from app.services.dashboard import snapshots
    import app.api.imports as ia
    with _test_db() as db:
        sm=sessionmaker(bind=db.get_bind()); monkeypatch.setattr(snapshots,"SessionLocal",sm); monkeypatch.setattr(ia,"SessionLocal",sm)
    h,mid=_authed_headers_and_member(client,"+919811122299",name="ASHA TEST PATEL")
    out={"log":[]}
    for fn in IDX[name]:
        r=client.post("/imports/parse",files={"file":(fn,open(P/fn,"rb").read(),"application/pdf")},data={"password":"MF@123","household_member_id":mid,"pan_disclaimer_version":PAN_DISCLAIMER_VERSION},headers=h)
        if r.status_code!=200: out["log"].append(("parse",r.status_code,r.text[:300])); break
        p=r.json(); confs=[{"temp_id":s["temp_id"],"amfi_code":s["suggested_amfi_code"]} for s in p["schemes"] if s["match_status"]!="confirmed" and s["suggested_amfi_code"]]
        body={"session_id":p["session_id"],"people":[{"person_key":x["person_key"],"scheme_confirmations":confs} for x in p["people"]]} if p["people"] else {"session_id":p["session_id"],"household_member_id":mid,"scheme_confirmations":confs}
        c=client.post("/imports/confirm",json=body,headers=h)
        out["log"].append((fn,c.status_code,c.json().get("added") if c.status_code==200 else c.text[:300]))
    s=client.get(f"/household-members/{mid}/sips",params={"include_stopped":True},headers=h).json()
    out["sips"]=[(x["scheme_name"][:14],x["sip_amount"],x["series_count"],x["status"],x["sip_date"],x["next_due_date"]) for x in s if "UTI" in x["scheme_name"].upper()]
    out["n_sips"]=len(s)
    m=client.get(f"/household-members/{mid}/sips/monthly",params={"year":2026,"month":12},headers=h).json()
    out["dec"]=[(x["date"],x["amount"],"expected" if x.get("expected") else "") for x in m if "UTI" in x["scheme_name"].upper()]
    db=_test_db()
    from app.models.folio import Folio
    from app.models.transaction import Transaction
    from app.services.dashboard.sip import _references
    fs=db.query(Folio).all(); ref=_references(db,fs)
    out["ref"]={f.folio_number:(str(ref.get(f.id)),str(f.last_seen_as_of),f.units_check) for f in fs}
    out["types"]=sorted({(t.type.value,(t.raw_description or "")[:40]) for t in db.query(Transaction) if t.type.value!="purchase_sip"})[:6]
    # Journal's own rule
    from app.services.events import generators as G
    from app.models.user import User, HouseholdMember
    import datetime as dt, inspect
    try:
        import traceback
        from types import SimpleNamespace
        u=db.query(User).first(); now=dt.datetime.now(dt.timezone.utc)
        ctx=SimpleNamespace(user_id=u.id,member_id=__import__("uuid").UUID(mid),now=now,import_id=None,period=None)
        out["journal_stopped"]=[e.facts["fund"][:4]+" "+e.facts["first_month"]+"/"+e.facts["second_month"] for e in G._sip_events(db,ctx)["sip_stopped"]]
    except Exception as e: out["journal_stopped"]=repr(e)[:300]
    json.dump(out,open(P.parent/f"out_{os.environ.get('TAG','base')}_{name}.json","w"),indent=1,default=str)
