"""T1: the FY drop-down offers only 2026-27 because the only seeded rule rows are tax_year='2026-27', effective_from 2026-04-01
(alembic 0067). Here we force a FY 2024-25 rule set (copy of the 2026-27 rows, dates moved; synthetic, test DB only; real
2024-25 law differs: 10%/15% before 23 Jul 2024) and show what the engine returns for a sale in that year."""
from datetime import date
from decimal import Decimal as D
import pytest
from tests.services.tax.test_lots import book  # noqa: F401
from tests.services.tax.conftest import tax_book  # noqa: F401
from app.models.tax import TaxRuleRow, TaxRuleStatus, MemberTaxProfile
from app.services.tax.report import tax_report, available_tax_years, NoTaxRule
from sqlalchemy import select

TODAY = date(2026, 11, 25)

def test_t1(tax_book):
    b = tax_book; db = b.db
    b.position(b.rahul, 'HDFC Corporate Bond Fund', date(2020, 5, 4), date(2025, 1, 20), units='1000', cost='100000',
               value='128000', category='Debt Scheme - Corporate Bond Fund')
    b.position(b.rahul, 'Alpha Flexi Cap', date(2022, 8, 5), date(2024, 11, 12), units='420.115', cost='42011.50',
               value='101911.50')
    db.add(MemberTaxProfile(member_id=b.rahul.id, regime='new', slab_rate=D('.30'), income_band='up_to_50l', residency='resident')); db.flush()
    print("\nT1 years offered by available_tax_years:", available_tax_years(db, today=TODAY))
    try:
        tax_report(db, member_ids=[b.rahul.id], tax_year='2024-25', today=TODAY)
    except NoTaxRule as e:
        print("T1 engine without a 2024-25 rule set ->", type(e).__name__, e)
    cols = [c.name for c in TaxRuleRow.__table__.columns if c.name not in ('id', 'created_at')]
    for row in db.scalars(select(TaxRuleRow).where(TaxRuleRow.tax_year == '2026-27')).all():
        v = {c: getattr(row, c) for c in cols}
        v.update(tax_year='2024-25', effective_from=date(2024, 4, 1), effective_to=date(2025, 3, 31), status=TaxRuleStatus.RETIRED, version_label='v2024.1-SYNTH')
        db.add(TaxRuleRow(**v))
    db.flush()
    print("T1 years offered after forcing a synthetic 2024-25 set:", available_tax_years(db, today=TODAY))
    r = tax_report(db, member_ids=[b.rahul.id], tax_year='2024-25', today=TODAY)
    print(f"T1 FY2024-25 forced: rule={r.rule_version} realised_st={r.realised_st} realised_lt={r.realised_lt} lt_exempt={r.lt_exempt} lt_taxable={r.lt_taxable} est_tax={r.estimated_tax} unavailable={[u.scheme_name for u in r.unavailable_funds]} warnings={r.warnings}")
    for p in r.parts: print("   part:", {k: v for k, v in vars(p).items() if not k.startswith('_') and not isinstance(v, (list, dict))} if hasattr(p, '__dict__') else p)
