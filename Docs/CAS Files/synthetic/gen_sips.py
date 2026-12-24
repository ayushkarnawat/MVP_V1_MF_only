"""28 invented statements, one per way a SIP can run, stop, pause or change (2026-12-24, stopped-SIPs work).

One investor, a fund that carries the case, and a second running SIP (Rs 2,000 on the 10th) in every file.
Expected answers: pdfs/sips/expected.json, written by hand from the rules (plan: Docs/superpowers/plans/
2026-12-23-load-times-sips-backend-plan.md, Task S1), never from the code's output. "Today" is 23 Dec 2026.
A case with two files is uploaded in the order _0, _1.

Run from this folder (needs reportlab + pikepdf):  python gen_sips.py
Password: MF@123
"""
from datetime import date, timedelta

import gen_realistic as r
import gen_scenarios as g
from pdf_dir import pdf_dir

D = g.D
r.register_funds(r.load_feed())
OUT = pdf_dir() / "sips"
OUT.mkdir(parents=True, exist_ok=True)
SIP="Systematic Investment Purchase"
def dt(y,m,d): return date(y,m,d)
def mk(rows, to, frm):
    """rows: (folio, fund, date, kind, amount, desc)"""
    L=g.Ledger(D(1))
    for f,k,d,kind,amt,desc in rows:
        if d>to: continue
        if kind=="buy": L.buy(f,"R_"+k,d,amt,desc,advisor="DIRECT")
        elif kind=="rev": L.reverse_last(f,"R_"+k,d)
        elif kind=="sell": L.redeem(f,"R_"+k,d,all_units=True)
        elif kind=="note": L.queue.append((d,len(L.queue),lambda s,f=f,k=k,d=d,desc=desc: s.hold(f,"R_"+k).rows.append(g.Row(d,desc,None,None,None,None)),(),{}))
    L.run()
    return L
def months(a,b,day,y=2026): return [dt(y,m,day) for m in range(a,b+1)]
def sip(ds,amt=5000,f="1001",k="UTI_N50",desc=SIP,total=None,start=0):
    return [(f,k,d,"buy",amt,f"{desc} - Instalment {start+i+1}"+(f"/{total}" if total else "")) for i,d in enumerate(ds)]
E=dt(2026,12,20); J=dt(2026,1,1)
other=sip(months(1,12,10),2000,"2002","PPFAS")   # a second running SIP so every file has news
C={
 "01_last_sep":(sip(months(1,9,5)),[(J,E)]),
 "02_last_aug":(sip(months(1,8,5)),[(J,E)]),
 "03_last_jul":(sip(months(1,7,5)),[(J,E)]),
 "04_running":(sip(months(1,12,5)),[(J,E)]),
 "05_since_last":(sip(months(1,5,5)),[(J,dt(2026,5,31)),(dt(2026,6,1),E)]),
 "06_full_again":(sip(months(1,5,5)),[(J,dt(2026,5,31)),(J,E)]),
 "07_old_stmt":(sip(months(1,8,5)),[(J,dt(2026,8,31))]),
 "08_twin":(sip(months(1,12,5))+sip(months(1,4,20)),[(J,E)]),
 "09_late_debit":(sip([dt(2026,1,31),dt(2026,3,2),dt(2026,3,31)]+[dt(2026,m,x) for m,x in [(4,30),(5,31),(6,30),(7,31),(8,31),(9,30),(10,31),(11,30)]]),[(J,E)]),
 "10_stepup":(sip(months(1,6,5))+sip(months(7,12,5),7500,start=6),[(J,E)]),
 "11_bounced":(sip(months(1,8,5))+[x for m in (9,10,11,12) for x in [("1001","UTI_N50",dt(2026,m,5),"buy",5000,SIP+f" - Instalment {m}"),("1001","UTI_N50",dt(2026,m,8),"rev",None,None)]],[(J,E)]),
 "12_finished":(sip(months(4,9,5),total=6),[(J,E)]),
 "13_plainword":([(f,k,d,kk,a,"Purchase - via Internet") for f,k,d,kk,a,_ in sip(months(1,12,5))],[(J,E)]),
 "14_note":(sip(months(1,8,5))+[("1001","UTI_N50",dt(2026,8,20),"note",None,"*** SIP Cancelled ***")],[(J,E)]),
 "15_soldout":(sip(months(1,11,5))+[("1001","UTI_N50",dt(2026,11,20),"sell",None,None)],[(J,E)]),
 "16_paused":(sip([dt(2026,m,5) for m in (1,2,3,4,5,9,10,11,12)]),[(J,E)]),
 "17_weekly":(sip([dt(2026,1,5)+timedelta(days=7*i) for i in range(34)],1000),[(J,E)]),
 "18_quarterly":(sip([dt(2025,m,5) for m in (1,4,7,10)]+[dt(2026,m,5) for m in (1,4,7,10)],15000),[(dt(2025,1,1),E)]),
 "19_samemonthchange":(sip(months(1,6,5))+sip([dt(2026,6,20)]+months(7,12,20),5000,start=6),[(J,E)]),
 "20_gap_running":(sip(months(1,12,5)),[(J,dt(2026,5,31)),(dt(2026,12,1),E)]),
 "21_gap_running_late":(sip(months(1,12,25)),[(J,dt(2026,5,31)),(dt(2026,12,1),E)]),
 "22_gap_stopped":(sip(months(1,5,5)),[(J,dt(2026,5,31)),(dt(2026,12,1),E)]),
 "23_twin_sameday":(sip(months(1,12,5))+sip(months(1,12,5)),[(J,E)]),
 "24_stop_then_smaller":(sip(months(1,6,5))+sip(months(9,12,5),2500),[(J,E)]),
 "25_two_amounts_one_stopped":(sip(months(1,12,5))+sip(months(1,8,12),3000),[(J,E)]),
 "26_statement_mid_oct":(sip(months(1,8,5)),[(J,dt(2026,10,20))]),
 "27_daily":(sip([dt(2026,6,1)+timedelta(days=i) for i in range(200) if (dt(2026,6,1)+timedelta(days=i)).weekday()<5],500),[(J,E)]),
 "28_quarterly_stopped":(sip([dt(2025,m,5) for m in (1,4,7,10)]+[dt(2026,m,5) for m in (1,4)],15000),[(dt(2025,1,1),E)]),
}


if __name__ == "__main__":
    count = 0
    for i, (name, (rows, statements)) in enumerate(C.items()):
        for j, (start, end) in enumerate(statements):
            g.STATEMENT_TO = end
            who = r.persona("s", "ASHA TEST PATEL", "AAAPT%04dK" % (1000 + i), 2026, None, "")
            pdf, _ = g.render(who, mk(rows + other, end, start), name, start)
            g.encrypt_pdf(pdf, g.PASSWORD, str(OUT / f"{name}_{j}.pdf"))
            count += 1
    print(len(C), "cases,", count, "files")
