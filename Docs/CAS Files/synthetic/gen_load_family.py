"""Two large invented statements for the load-time work (2026-12-24).

  load_1_long_history.pdf   one investor, 45 funds, 78 monthly SIP payments each, about 3,500 rows
  load_2_family_of_six.pdf  one statement with six people, 5 funds each

A "hidden duplicate" member (Portfolio leaves out an empty member whose name equals another's) cannot come from
a statement: after importing load_2, add one more member named "Kavya Test Menon" in the app and leave it empty.

Fund names and NAVs come from the saved AMFI feed; people, PANs, folios and amounts are invented.
Run from this folder (needs reportlab + pikepdf):  python gen_load_family.py
Password: MF@123
"""
from __future__ import annotations

from datetime import date

import gen_big_family as b
import gen_scenarios as g
from pdf_dir import pdf_dir

START = date(2020, 1, 1)
SIX = ["KAVYA", "NIKHIL", "TARA", "OMKAR", "LEELA", "VIKRAM"]


def person(i: int, name: str) -> g.Persona:
    return g.Persona(f"load{i}", f"{name} TEST MENON", "AAAPL%04dK" % (2000 + i), f"load{i}@example.com", 2020, None,
                     [("6yr", START)], None, "")


def ledger(funds, folio: int, months: int) -> g.Ledger:
    L = g.Ledger(g.D(1))
    for n, f in enumerate(funds):
        L.sip(str(folio + n), f.key, START, months, 2000 + 500 * (n % 7), day=1 + n % 27, advisor="DIRECT")
    L.run()
    return L


def main() -> None:
    funds = b.make_funds((b.AYUSH_ISINS + b.ANAND_ISINS)[:45], b.load_feed(), 0.8)
    out = pdf_dir() / "sips"
    out.mkdir(parents=True, exist_ok=True)
    one = person(0, "MEERA")
    family = [(person(i + 1, n), ledger(funds[i * 5:i * 5 + 5], 5000000 + i * 100, 60)) for i, n in enumerate(SIX)]
    for name, (who, book), extra in (("load_1_long_history.pdf", (one, ledger(funds, 4000000, 78)), []),
                                     ("load_2_family_of_six.pdf", family[0], family[1:])):
        pdf, truth = g.render(who, book, "6yr", START, extra=extra)
        g.encrypt_pdf(pdf, g.PASSWORD, str(out / name))
        print(name, len(truth["funds"]), "funds,", sum(t["rows"] for t in truth["funds"]), "rows")


if __name__ == "__main__":
    main()
