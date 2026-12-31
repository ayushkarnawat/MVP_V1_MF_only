"""Made-up families for the pop-up and for two people on opposite sides of one fund."""
from datetime import date, datetime, timezone
from decimal import Decimal as D
from itertools import count

from app.models.enums import AssetType, DisclosureBatchStatus, ImportStatus, Relationship, TransactionType as T
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import DisclosureBatch, NavHistory, Scheme, SchemeHolding, StockMaster
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User

SEED, TODAY = 20261231, date(2026, 12, 29)
_numbers = count(1)


def add(db, *rows):
    db.add_all(rows)
    db.flush()
    return rows[0]


def fund(db, name, category='Equity Scheme - Flexi Cap Fund', sector=None, prices=(), family_key=None, plan='direct'):
    row = add(db, Scheme(name=name, amc_name='Invented AMC', sebi_category=category, plan_type=plan, option_kind='growth',
                         is_active=True, family_key=family_key or f'made-up-{next(_numbers)}'))
    db.add_all(NavHistory(scheme_id=row.id, date=on, nav=D(nav)) for on, nav in prices)
    if sector:                                    # ten companies of one sector, 9% each
        batch = add(db, DisclosureBatch(scheme_id=row.id, amc_name=row.amc_name, as_of_date=date(2026, 11, 30), status=DisclosureBatchStatus.WRITTEN))
        for _ in range(10):
            isin = f'SYN{next(_numbers):09d}'
            db.add(StockMaster(isin=isin, name=f'Invented Company {isin}', sector=sector, source='synthetic', as_of_date=TODAY))
            db.add(SchemeHolding(batch_id=batch.id, instrument_name=isin, isin=isin, asset_type=AssetType.EQUITY_DOMESTIC, market_value=D('1'), pct_to_nav=D('9')))
        db.add(SchemeHolding(batch_id=batch.id, instrument_name='Cash', asset_type=AssetType.OTHER, market_value=D('1'), pct_to_nav=D('10')))
    db.flush()
    return row


def family(db, *people):
    """people: (name, relationship). Returns the user and the members in the same order."""
    now = datetime.now(timezone.utc)
    user = add(db, User(phone_number=f'+9190{next(_numbers):08d}', created_at=now))
    members = [HouseholdMember(user_id=user.id, name=name, relationship=kind, created_at=now) for name, kind in people]
    add(db, *members)
    return user, members


def holder(db, member, scheme):
    folio = add(db, Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number=f'SYN-{next(_numbers)}', last_seen_as_of=TODAY))
    imported = add(db, Import(household_member_id=member.id, status=ImportStatus.IMPORT_SUCCESSFUL, uploaded_at=datetime.now(timezone.utc)))
    def trade(kind, on, units, nav):
        return add(db, Transaction(folio_id=folio.id, import_id=imported.id, type=kind, date=on, units=D(units), nav=D(nav),
                                   amount=(D(units) * D(nav)).quantize(D('0.01'))))
    return trade


def indian(value: D) -> str:
    """₹1,42,000.50, written here on its own so that the app's writing is really checked."""
    whole, paise = f'{abs(value):.2f}'.split('.')
    head, tail = whole[:-3], whole[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return '₹' + ','.join([*parts, tail]) + (f'.{paise}' if paise != '00' else '')


def report(name, wrong, total):
    print(f'\n{name}: {total - len(wrong)} of {total} right')
    assert not wrong, '\n'.join(wrong[:10])


SELF, SPOUSE, CHILD, BUY, SELL = Relationship.SELF, Relationship.SPOUSE, Relationship.CHILD, T.PURCHASE, T.REDEMPTION
