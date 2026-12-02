"""Per-member changes introduced by one confirmed statement."""

import uuid
from decimal import Decimal

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models.enums import ImportStatus, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.dashboard.holdings import _process_folio_lots
from app.services.folio_health.mask import mask_folio
from app.services.folio_health.missing import missing_folios
from app.services.import_.coverage import _folios_of_import, source_of
from app.services.import_.new_funds import find_new_funds
from app.services.import_.schemas import ChangeBreakdownOut, ChangeSummaryOut, MissingFolioOut
from app.services.lot_rules import LOT_CONSUMING_TYPES


def portfolio_value(db: Session, member_id: uuid.UUID, *, empty_value: Decimal | None = None) -> Decimal | None:
    total = Decimal('0')
    held = False
    for folio in db.query(Folio).filter_by(household_member_id=member_id):
        rows = db.query(Transaction).filter_by(folio_id=folio.id).order_by(
            Transaction.date, case((Transaction.type.in_(LOT_CONSUMING_TYPES), 1), else_=0), Transaction.id).all()
        units = _process_folio_lots(rows)[0]
        if units <= Decimal('0.001'):
            continue
        nav = db.query(NavHistory.nav).filter_by(scheme_id=folio.scheme_id).order_by(NavHistory.date.desc()).first()
        if nav is None:
            return None
        held = True
        total += units * nav[0]
    return total if held else empty_value


def build_change_summary(db: Session, *, import_id: uuid.UUID, member_id: uuid.UUID,
                         before_value: Decimal | None) -> ChangeSummaryOut:
    record = db.get(Import, import_id)
    member = db.get(HouseholdMember, member_id)
    if record is None or member is None or record.household_member_id != member_id:
        raise ValueError('Import belongs to another member')
    previous = db.query(Import).filter(Import.household_member_id == member_id,
        Import.status == ImportStatus.CONFIRMED, Import.id != import_id).all()
    replaces = max((r.statement_to_date for r in previous if source_of(r) == source_of(record)
                    and r.statement_to_date is not None), default=None)
    counts = db.query(Transaction.type, func.count()).join(Folio, Folio.id == Transaction.folio_id).filter(
        Transaction.import_id == import_id, Folio.household_member_id == member_id).group_by(Transaction.type).all()
    breakdown = ChangeBreakdownOut()
    categories = {TransactionType.PURCHASE_SIP: 'sip_instalments', TransactionType.PURCHASE: 'purchases',
        TransactionType.REDEMPTION: 'redemptions', TransactionType.SWITCH_IN: 'switches', TransactionType.SWITCH_OUT: 'switches'}
    for kind, count in counts:
        category = categories.get(kind, 'other')
        setattr(breakdown, category, getattr(breakdown, category) + count)
    previous_folios = set().union(*(_folios_of_import(db, row) for row in previous))
    after_value = portfolio_value(db, member_id, empty_value=Decimal('0'))
    missing = []
    for gap in missing_folios(db, member_id):
        if gap.newer_import_id != import_id:
            continue
        folio = db.get(Folio, gap.folio_id)
        scheme = db.get(Scheme, folio.scheme_id)
        missing.append(MissingFolioOut(folio_masked=mask_folio(folio.folio_number), fund_name=scheme.name,
                                      last_seen_as_of=gap.last_seen_as_of))
    return ChangeSummaryOut(member_id=member_id, member_name=member.name, statement_to=record.statement_to_date,
        replaces_to=replaces, new_transactions=sum(count for _, count in counts), breakdown=breakdown,
        new_funds=[fund.scheme_name for fund in find_new_funds(db, import_id, member_id)],
        new_folios=len(_folios_of_import(db, record) - previous_folios),
        value_change=after_value - before_value if after_value is not None and before_value is not None else None,
        missing_folios=missing)
