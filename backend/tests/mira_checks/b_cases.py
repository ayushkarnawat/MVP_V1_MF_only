"""Shared synthetic builders and failure formatting for 6b Mira check scripts."""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from app.models.enums import ImportStatus, PlanType, Relationship, SchemePlanType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember, User
from app.services.explore.normalise import search_key
from app.services.mira.schemas import Lang
from app.services.mira.status import set_preferences

SEED = 20261231


def make_user(db, *, phone: str, lang: Lang = 'en') -> User:
    user = User(phone_number=phone, created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    if lang != 'en':
        set_preferences(db, user, language=lang)
    return user


def make_member(
    db,
    user: User,
    *,
    name: str,
    relationship: Relationship = Relationship.SELF,
) -> HouseholdMember:
    member = HouseholdMember(
        user_id=user.id,
        name=name,
        relationship=relationship,
        created_at=datetime.now(timezone.utc),
    )
    db.add(member)
    db.flush()
    return member


def make_scheme(
    db,
    *,
    name: str,
    base_name: str,
    amfi: int,
    plan_type: SchemePlanType = SchemePlanType.DIRECT,
    family_key: str | None = None,
    sebi_category: str = 'Equity Scheme - Flexi Cap Fund',
    amc_name: str = 'Invented AMC',
) -> Scheme:
    scheme = Scheme(
        name=name,
        base_name=base_name,
        amfi_code=amfi,
        amc_name=amc_name,
        sebi_category=sebi_category,
        plan_type=plan_type,
        family_key=family_key,
        search_key=search_key(name, amc_name),        # as the fund list stores it
    )
    db.add(scheme)
    db.flush()
    return scheme


def add_holding(
    db,
    member: HouseholdMember,
    scheme: Scheme,
    *,
    folio_number: str,
    units: Decimal,
    nav: Decimal = Decimal('50.0000'),
    txn_type: TransactionType = TransactionType.PURCHASE,
    txn_date: date = date(2025, 1, 10),
    on: date = date(2026, 12, 29),
    last_seen_as_of: date | None = None,
) -> tuple[Folio, Import]:
    folio = Folio(
        household_member_id=member.id,
        scheme_id=scheme.id,
        folio_number=folio_number,
        plan_type=PlanType.DIRECT if scheme.plan_type == SchemePlanType.DIRECT else PlanType.REGULAR,
        last_seen_as_of=last_seen_as_of or on,
    )
    db.add(folio)
    db.flush()
    imp = Import(
        household_member_id=member.id,
        status=ImportStatus.CONFIRMED,
        uploaded_at=datetime.now(timezone.utc),
    )
    db.add(imp)
    db.flush()
    txn = Transaction(
        folio_id=folio.id,
        import_id=imp.id,
        type=txn_type,
        date=txn_date,
        amount=units * nav,
        units=units,
        nav=nav,
    )
    db.add(txn)
    db.flush()
    db.add(TransactionImport(transaction_id=txn.id, transaction_date=txn.date, import_id=imp.id))
    if db.get(NavHistory, (scheme.id, on)) is None:
        db.add(NavHistory(scheme_id=scheme.id, date=on, nav=nav))
    db.flush()
    return folio, imp


def format_failures(label: str, total: int, failures: list[str]) -> str:
    shown = '\n'.join(failures[:10])
    extra = f'\n... and {len(failures) - 10} more' if len(failures) > 10 else ''
    return f'{label}: {total - len(failures)} of {total} right\n{shown}{extra}'
