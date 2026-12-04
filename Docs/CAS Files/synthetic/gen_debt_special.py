"""Debt special-case fixtures (P5 Task 1, 2026-12-04). Everything invented: people, PANs,
folios, funds, ISINs (made up on purpose, like the merged-away fund in gen_scenarios.py) and
NAVs. Four encrypted CAS PDFs and the matching MF Central mock (JSON) of the same events:

  d1_side_pocket_*.pdf       a side pocket created mid-statement (23 Jan 2026): original cost
                             2,50,000, main NAV 38.12, pocket NAV 6.73 -> expected split
                             2,12,486.06 main / 37,513.94 pocket (the P5 known answer)
  d2_fmp_matured_*.pdf       an FMP bought in the window (14 Oct 2025) and matured in it (15 Apr 2026)
  d3_idcw_tds_*.pdf          an IDCW payout with a TDS line (26 Dec 2025: 7,999.60 net + 799.96 TDS) and
                             one payout without TDS (26 Mar 2026, below the threshold)
  d4_wound_up_*.pdf          a wound-up scheme with three recovery payments, units left at the last NAV

Like gen_realistic.py it only ADDS files and truth.json entries. Run from this folder
(needs reportlab + pikepdf):  python gen_debt_special.py     Password: MF@123. PDFs go to pdfs/debt/.
Every ledger operation here takes an explicit NAV, so the known answers are exact.
"""
from __future__ import annotations

import json
from datetime import date
from decimal import Decimal as D

import gen_scenarios as g
from pdf_dir import pdf_dir

OUT = pdf_dir() / "debt"
START = date(2025, 10, 1)

g.F.update({f.key: f for f in [
    g.Fund("UCO_MAIN", "UC101DG", "Unifund Credit Opportunities Fund - Direct Plan - Growth", "INF000D01AA1",
           "Unifund Mutual Fund", D("38.4000"), 0.0, equity=False),
    g.Fund("UCO_POCKET", "UC101SP", "Unifund Credit Opportunities Fund - Direct Plan - Segregated Portfolio 1 "
           "(9.10% Example Finance Ltd-15jan27) - Growth", "INF000D01AB9", "Unifund Mutual Fund", D("6.9100"), 0.0,
           equity=False),
    g.Fund("UNI_FMP71", "UF071DC", "Unifund Fixed Maturity Plan - Series 71 - 183 Days - Direct Plan - Growth",
           "INF000D01AC7", "Unifund Mutual Fund", D("10.3650"), 0.0, equity=False, dead_on=date(2026, 4, 15)),
    g.Fund("UNI_CB_IDCW", "UC202DI", "Unifund Corporate Bond Fund - Direct Plan - IDCW Payout", "INF000D01AD5",
           "Unifund Mutual Fund", D("21.6200"), 0.0, equity=False),
    g.Fund("UNI_WIND", "UW303DG", "Unifund Short Term Opportunities Fund - Direct Plan - Growth (Winding Up)",
           "INF000D01AE3", "Unifund Mutual Fund", D("4.1250"), 0.0, equity=False),
]})


class DebtLedger(g.Ledger):
    """Ledger operations that take the NAV (and so the units) explicitly."""

    @g._scheduled
    def buy_at(self, folio, key, d, gross, nav, desc="Purchase"):
        h = self.hold(folio, key, "DIRECT")
        gross, nav = g.q2(D(gross)), D(nav)
        stamp = g.q2(gross * D("0.00005")) if d >= g.STAMP_FROM else None
        units = g.q3((gross - (stamp or 0)) / nav)
        h.lots.append([units, gross / units])
        self._row(h, d, desc, gross - (stamp or 0), units, nav, stamp=stamp)

    @g._scheduled
    def redeem_at(self, folio, key, d, nav, fraction=None, all_units=False, desc="Redemption"):
        h = self.hold(folio, key)
        nav = D(nav)
        units = h.bal if all_units else g.q3(h.bal * D(str(fraction)))
        amount = g.q2(units * nav)
        self._consume(h, units)
        self._row(h, d, desc, -amount, -units, nav)

    @g._scheduled
    def side_pocket(self, folio, key, pocket_key, d, pocket_nav):
        """Credit event: same units allotted in the pocket, printed at the pocket NAV. The statement
        itself shows the pocket at zero cost (the long-standing CAMS behaviour that P5 fixes)."""
        h, pocket = self.hold(folio, key), self.hold(folio, pocket_key)
        pocket.lots.append([h.bal, D("0")])
        self._row(pocket, d, "Segregated Portfolio Units Allotted", g.q2(h.bal * D(pocket_nav)), h.bal, D(pocket_nav))

    @g._scheduled
    def idcw_paid_tds(self, folio, key, d, rate, tds_pct=None):
        h = self.hold(folio, key)
        net = g.q2(h.bal * D(str(rate)))
        self._row(h, d, f"IDCW Paid @ Rs.{rate} per unit", net, None, None)
        if tds_pct:
            h.rows.append(g.Row(d, "*** TDS ***", g.q2(net * D(str(tds_pct))), None, None, None))


def build_d1(L):
    L.buy_at("7101234 / 5", "UCO_MAIN", date(2024, 2, 12), 250000, "44.8500")
    L.side_pocket("7101234 / 5", "UCO_MAIN", "UCO_POCKET", date(2026, 1, 23), "6.7300")


def build_d2(L):
    L.buy_at("7202345", "UNI_FMP71", date(2025, 10, 14), 500000, "10.0000", desc="NFO Allotment - New Fund Offer")
    L.redeem_at("7202345", "UNI_FMP71", date(2026, 4, 15), "10.3650", all_units=True, desc="Redemption - Maturity")


def build_d3(L):
    L.buy_at("7303456", "UNI_CB_IDCW", date(2023, 5, 8), 860000, "21.5000")
    L.idcw_paid_tds("7303456", "UNI_CB_IDCW", date(2025, 12, 26), "0.20", tds_pct="0.10")
    L.idcw_paid_tds("7303456", "UNI_CB_IDCW", date(2026, 3, 26), "0.05")


def build_d4(L):
    L.buy_at("7404567", "UNI_WIND", date(2019, 6, 10), 800000, "12.4000")
    L.redeem_at("7404567", "UNI_WIND", date(2025, 12, 18), "6.2000", fraction=0.25,
                desc="Redemption - Recovery on Winding Up")
    L.redeem_at("7404567", "UNI_WIND", date(2026, 3, 12), "5.1000", fraction=0.15,
                desc="Redemption - Recovery on Winding Up")
    L.redeem_at("7404567", "UNI_WIND", date(2026, 6, 25), "4.6000", fraction=0.10,
                desc="Redemption - Recovery on Winding Up")


def persona(slug, name, pan, build, note):
    return g.Persona(slug, name, pan, f"{slug}@example.com", 2019, D("0"), [], build, note)


CASES = [
    ("d1_side_pocket_1yr.pdf", persona("d1", "MEERA ASHOK DESHPANDE", "ABMPD1123K", build_d1, "side pocket"),
     {"expected_split": {"original_cost": "250000.00", "main_nav": "38.12", "pocket_nav": "6.73",
                         "main_cost": "212486.06", "pocket_cost": "37513.94"}}),
    ("d2_fmp_matured_1yr.pdf", persona("d2", "SANJAY MOHAN BHATT", "BCNPB2234L", build_d2, "FMP bought and matured"),
     {"expected_gain": "18224.09", "maturity": "2026-04-15", "note": "cost 5,00,000 incl. 25.00 stamp duty"}),
    ("d3_idcw_tds_1yr.pdf", persona("d3", "KAVITA RAJESH PILLAI", "CDQPP3345M", build_d3, "IDCW payout with TDS"),
     {"expected_gross_inflows": [{"date": "2025-12-26", "net": "7999.60", "tds": "799.96", "gross": "8799.56"},
                                 {"date": "2026-03-26", "net": "1999.90", "tds": "0.00", "gross": "1999.90"}]}),
    ("d4_wound_up_1yr.pdf", persona("d4", "HARISH GOPAL NAIR", "DEQPN4456N", build_d4, "wound-up scheme"),
     {"note": "three recovery redemptions; the remaining units stay held at the last NAV (4.1250)"}),
]


def mf_central_mock(truth, ledger):
    """The same events in the MF Central style (JSON per scheme, typed transactions). The layout is
    INVENTED for testing: the repo has no MF Central sample yet, align it once a real one exists."""
    kinds = (("segregat", "SEGREGATION"), ("idcw", "DIVIDEND_PAYOUT"), ("tds", "TDS"), ("stamp", "STAMP_DUTY"),
             ("maturity", "REDEMPTION"), ("redemption", "REDEMPTION"), ("nfo", "PURCHASE"), ("purchase", "PURCHASE"))
    schemes = []
    for h, open_bal, rows, close, nav_date, nav, cost in ledger.window(START, g.STATEMENT_TO):
        tx = []
        for r in rows:
            low = r.desc.lower()
            tx.append({"date": str(r.d), "type": next(t for k, t in kinds if k in low), "narration": r.desc,
                       "amount": str(abs(r.amount)) if r.amount is not None else None,
                       "units": str(r.units) if r.units is not None else None,
                       "nav": str(r.nav) if r.nav is not None else None})
        schemes.append({"amc": h.fund.amc, "folio": h.folio, "isin": h.fund.isin, "scheme": h.fund.name,
                        "opening_units": str(open_bal), "closing_units": str(close), "transactions": tx})
    return {"source": "mf-central-mock", "investor": truth["investor"], "from": str(START),
            "to": str(g.STATEMENT_TO), "schemes": schemes}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tp = g.HERE / "truth.json"
    data = json.loads(tp.read_text(encoding="utf-8"))
    for fname, p, expect in CASES:
        L = DebtLedger(D("1"))
        p.build(L)
        L.run()
        pdf, truth = g.render(p, L, "1yr", START)
        truth["expected"] = expect
        g.encrypt_pdf(pdf, g.PASSWORD, str(OUT / fname))
        mock = mf_central_mock(truth, L)
        (OUT / fname.replace(".pdf", ".mfcentral.json")).write_text(
            json.dumps(mock, indent=1), encoding="utf-8", newline="\n")
        data[fname] = truth
        print(f"{fname:26} funds={len(truth['funds'])} rows={sum(t['rows'] for t in truth['funds']):2}")
    tp.write_text(json.dumps(data, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
