"""DB-16..20: real parser + real engine on the repo's synthetic debt CAS (d1..d4). Prints actual vs expected."""
import os, json
from datetime import date
from decimal import Decimal as D
from pathlib import Path
import pytest
from tests.services.dashboard.test_debt_closed_holdings import portfolio, fund, txn, rows  # noqa: F401
from app.models.enums import TransactionType as T
from app.services.dashboard import holdings as engine
from app.services.import_.parser import parse_cas_pdf_bytes
from app.services.segregation import split_cost
from app.services.dashboard.xirr import portfolio_cash_flows
from app.models.transaction import Transaction
from uuid import uuid4
SYN = Path(os.environ["QA_BACKEND"]).parent / "Docs/CAS Files/synthetic/pdfs/debt"
def parsed(prefix):
    return parse_cas_pdf_bytes(next(SYN.glob(prefix + "*_1yr.pdf")).read_bytes(), "MF@123")

def test_db16_side_pocket():
    r = parsed("d1")
    seg = [t for t in r.transactions if t.txn_type == T.SEGREGATION][0]
    s = split_cost(D("250000.00"), D("38.12"), D("6.73"))
    print(f"\nDB-16 parsed pocket NAV={seg.nav} units={seg.units} txn_amount={seg.amount}; split_cost main={s.main_cost} pocket={s.pocket_cost} share={s.main_share}")
    assert s.main_cost == D("212486.06") and s.pocket_cost == D("37513.94")

def test_db17_fmp(portfolio):
    p = portfolio
    r = parsed("d2")
    print("\nDB-17 parsed:", [(t.txn_date.isoformat(), t.txn_type.value, str(t.amount), str(t.units)) for t in r.transactions])
    _, folio = fund(p, r.transactions[0].scheme_name, nav="10", nav_date=date(2025, 10, 14))
    for t in r.transactions:
        if t.txn_type == T.STAMP_DUTY: continue
        txn(p, folio, t.txn_type, t.txn_date, str(t.amount), str(abs(t.units)), str(t.nav),
            stamp_duty=D("25") if t.txn_type == T.PURCHASE else None)
    [c] = engine.compute_realized_summary(p.db, [p.member.id]).funds
    print(f"DB-17 actual: closed_reason={c.closed_reason} payout={c.payout} gain={c.gain} xirr={c.xirr}  expected gain 18224.09")
    assert c.gain == "18224.09"

def test_db18_idcw_tds():
    r = parsed("d3")
    folio = uuid4()
    tx = [Transaction(id=uuid4(), folio_id=folio, type=t.txn_type, date=t.txn_date, amount=t.amount or D(0), units=t.units or D(0), nav=t.nav or D(0)) for t in r.transactions]
    pays = [(t.date.isoformat(), t.type.value, str(t.amount)) for t in tx if t.type.value in ("dividend_payout", "tds")]
    flows = portfolio_cash_flows(tx, D(0), price_date=date(2026, 10, 5))
    print("\nDB-18 parsed payout/TDS rows:", pays)
    print("DB-18 inflows in return calc:", [(d.isoformat(), str(a)) for d, a in flows if a > 0 and d in (date(2025,12,26), date(2026,3,26))], "expected gross 8799.56 and 1999.90")
    g = {d: a for d, a in flows}
    assert g[date(2025,12,26)] == D("8799.56") and g[date(2026,3,26)] == D("1999.90")

def test_db20_wound_up(portfolio):
    p = portfolio
    r = parsed("d4")
    _, folio = fund(p, r.transactions[0].scheme_name, nav="4.1250", nav_date=date(2026, 10, 5))
    txn(p, folio, T.PURCHASE, date(2019, 6, 10), "800000", "64516.129", "12.4000")
    for t in r.transactions:
        txn(p, folio, t.txn_type, t.txn_date, str(t.amount), str(abs(t.units)), str(t.nav))
    [row] = rows(p)
    print(f"\nDB-20 actual: status={row.status} units={row.units_held} nav_unavailable={row.nav_unavailable} value={row.current_value} (expected 37016.129 x 4.1250 = {D('37016.129')*D('4.1250'):.2f})")
    assert row.status == "wound_up" and D(row.current_value).quantize(D("0.01")) == D("152691.53")
