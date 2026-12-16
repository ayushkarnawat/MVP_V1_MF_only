"""Q1: reproduce the Returns column base on synthetic r1 (Riya) UTI Nifty 50 and SBI Liquid, real code.
Run: python -I? no: python q1_returns_base.py <backend_dir> <synthetic_dir>"""
import sys
from decimal import Decimal as D
from pathlib import Path
from uuid import uuid4
from datetime import date
backend, syn = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(backend))
from app.services.import_.parser import parse_cas_pdf_bytes
from app.models.transaction import Transaction
from app.services.dashboard.xirr import portfolio_cash_flows, portfolio_xirr_display
VAL = {"UTI": {}, "SBI": {}}
def run(pdf, key, value, price_date, who):
    r = parse_cas_pdf_bytes((syn/"pdfs/realistic"/pdf).read_bytes(), "MF@123")
    rows = [t for t in r.transactions if key.lower() in t.scheme_name.lower()]
    folio = uuid4()
    tx = [Transaction(id=uuid4(), folio_id=folio, type=t.txn_type, date=t.txn_date, amount=t.amount or D(0),
                      units=t.units or D(0), nav=t.nav or D(0)) for t in rows]
    flows = portfolio_cash_flows(tx, D(value), price_date=price_date)
    d = portfolio_xirr_display(None, flows)
    paid = sum(-a for _, a in flows if a < 0); rec = sum(a for _, a in flows if a > 0)
    print(f"{who} {key}: types={sorted({t.type.value for t in tx})} paid={paid} received_incl_value={rec} "
          f"ret={float(d.since_purchase_return)*100:.2f}%")
    for t in tx:
        if t.type.value in ("reversal","redemption"): print("   ", t.date, t.type.value, t.amount)
run("r1_first_jobber_riya_3yr.pdf", "UTI Nifty 50", "252769.68", date(2025,10,5), "Riya(stmt value)")
run("r1_first_jobber_riya_3yr.pdf", "Sbi Liquid", "36189.07", date(2025,10,5), "Riya(stmt value)")
