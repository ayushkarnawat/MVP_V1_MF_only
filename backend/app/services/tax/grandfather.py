"""Grandfather valuation readers. Historical NAV fetches are explicit script actions."""
from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.folio import Folio
from app.services.lot_rules import LOT_ADDING_TYPES
from app.services.tax.classes import TaxClass, tax_class_for
from app.services.tax.rules import TaxRule, rule_for


def grandfather_nav(db: Session, scheme_id: UUID, rule: TaxRule) -> Decimal | None:
    if rule.grandfather_date is None or rule.tax_class != TaxClass.EQUITY_ORIENTED:
        return None
    return db.scalar(select(NavHistory.nav).where(
        NavHistory.scheme_id == scheme_id,
        NavHistory.date <= rule.grandfather_date,
        NavHistory.date >= rule.grandfather_date - timedelta(days=7),
    ).order_by(NavHistory.date.desc()).limit(1))


def missing_grandfather_navs(db: Session) -> list[UUID]:
    on = datetime.now(ZoneInfo('Asia/Kolkata')).date()
    candidates = db.execute(select(Scheme, Transaction.date).join(Folio, Folio.scheme_id == Scheme.id)
        .join(Transaction, Transaction.folio_id == Folio.id)
        .where(Transaction.type.in_(LOT_ADDING_TYPES), Transaction.type != 'opening_balance',
               Transaction.date <= on).distinct()).all()
    missing = set()
    for scheme, bought_on in candidates:
        cls = tax_class_for(scheme, on)
        if cls != TaxClass.EQUITY_ORIENTED:
            continue
        rule = rule_for(db, cls, on, bought_on=bought_on)
        if rule.grandfather_date and bought_on <= rule.grandfather_date and grandfather_nav(db, scheme.id, rule) is None:
            missing.add(scheme.id)
    return sorted(missing)
