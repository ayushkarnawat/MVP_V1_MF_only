from datetime import date, datetime, timezone
from decimal import Decimal as D
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.models.enums import ImportStatus, TransactionType as T
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.tax import MemberTaxProfile
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember
from tests.services.tax.test_lots import book  # noqa: F401


@pytest.fixture
def tax_book(book):
    db, rahul, _, _, _, _ = book
    rahul.name = 'Rahul'
    now = datetime(2026, 11, 25, tzinfo=timezone.utc)

    def member(name):
        row = HouseholdMember(user_id=rahul.user_id, name=name, created_at=now)
        db.add(row); db.flush()
        return row

    def position(owner, name, bought, sold=None, *, units='100', cost='10000', value='13000',
                 category='Equity Scheme - Flexi Cap', links=(0,), opening=False, nav='150'):
        scheme = Scheme(name=name, amc_name=name.split()[0], sebi_category=category)
        db.add(scheme); db.flush()
        folio = Folio(household_member_id=owner.id, scheme_id=scheme.id, folio_number='SYN-'+str(uuid4()))
        imports = [Import(household_member_id=owner.id, status=ImportStatus.CONFIRMED,
            source_tab=source, statement_to_date=date(2026, 11, 25), uploaded_at=now, confirmed_at=now)
            for source in ('cas', 'mfcentral')]
        db.add_all([folio, *imports]); db.flush()

        def txn(kind, on, amount, quantity):
            row = Transaction(folio_id=folio.id, import_id=imports[links[0]].id, date=on,
                type=kind, units=D(quantity), amount=D(amount), nav=D('100'))
            db.add(row); db.flush()
            for i in links:
                db.add(TransactionImport(transaction_id=row.id, transaction_date=row.date, import_id=imports[i].id))
            db.flush()
            return row

        purchase = txn(T.OPENING_BALANCE if opening else T.PURCHASE, bought, cost, units)
        sale = txn(T.REDEMPTION, sold, value, units) if sold else None
        if nav is not None:
            db.add(NavHistory(scheme_id=scheme.id, date=date(2026, 11, 24), nav=D(nav)))
        if bought <= date(2018, 1, 31) and not opening:
            db.add(NavHistory(scheme_id=scheme.id, date=date(2018, 1, 31), nav=D('50')))
        db.flush()
        return SimpleNamespace(scheme=scheme, folio=folio, purchase=purchase, sale=sale, txn=txn)

    return SimpleNamespace(db=db, rahul=rahul, member=member, position=position)


@pytest.fixture
def rahul_x1(tax_book):
    b = tax_book
    b.position(b.rahul, 'Beacon Large Cap', date(2018, 1, 14), date(2026, 6, 12),
               units='1210.400', cost='121040', value='247540')
    b.position(b.rahul, 'Alpha Flexi Cap', date(2022, 8, 5), date(2026, 8, 10),
               units='420.115', cost='42011.50', value='101911.50')
    b.position(b.rahul, 'Crest Mid Cap', date(2026, 2, 3), date(2026, 9, 18),
               units='880', cost='88000', value='130300')
    b.db.add(MemberTaxProfile(member_id=b.rahul.id, regime='new', slab_rate=D('.30'),
                             income_band='up_to_50l', residency='resident'))
    b.db.flush()
    return b.rahul
