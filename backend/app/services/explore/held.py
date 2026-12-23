"""Household holdings without prices, cached snapshots or writes."""

from collections.abc import Collection
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.enums import TransactionType
from app.models.folio import Folio
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.lot_rules import LOT_ADDING_TYPES, LOT_CONSUMING_TYPES


def _folio_balances(user_id: UUID | None = None, scheme_ids: Collection[UUID] | None = None):
    zero = Decimal("0")
    delta = case(
        (Transaction.type.in_(LOT_ADDING_TYPES), Transaction.units),
        (Transaction.type.in_(LOT_CONSUMING_TYPES),
         -case((Transaction.units > zero, Transaction.units), else_=zero)),
        else_=zero,
    )
    order = (
        Transaction.date,
        case((Transaction.type.in_(LOT_CONSUMING_TYPES), 2),
             (Transaction.type == TransactionType.SEGREGATION, 1), else_=0),
        Transaction.id,
    )
    rows = select(
        Folio.id.label("folio_id"), Folio.scheme_id,
        HouseholdMember.id.label("member_id"), HouseholdMember.name,
        HouseholdMember.user_id,
        delta.label("delta"),
        func.sum(delta).over(partition_by=Folio.id, order_by=order,
                             rows=(None, 0)).label("running_units"),
    ).select_from(Transaction).join(Folio, Folio.id == Transaction.folio_id).join(
        HouseholdMember, HouseholdMember.id == Folio.household_member_id,
    )
    if user_id is not None:
        rows = rows.where(HouseholdMember.user_id == user_id)
    if scheme_ids is not None:
        rows = rows.where(Folio.scheme_id.in_(scheme_ids))
    running = rows.subquery()
    # FIFO and reversal consume at most the available lots. Subtracting the
    # lowest negative prefix reproduces that floor at zero, before combining
    # folios. Round to the schema's unit scale for SQLite's SUM arithmetic.
    minimum = func.min(running.c.running_units)
    balances = select(
        running.c.scheme_id, running.c.member_id, running.c.name, running.c.user_id,
        func.round(func.sum(running.c.delta) - case(
            (minimum < zero, minimum), else_=zero,
        ), 3).label("units"),
    ).group_by(running.c.folio_id, running.c.scheme_id,
               running.c.member_id, running.c.name, running.c.user_id).subquery()
    return balances


def _held_members(user_id: UUID, scheme_ids: Collection[UUID] | None = None):
    balances = _folio_balances(user_id, scheme_ids)
    return select(balances.c.scheme_id, balances.c.member_id, balances.c.name).group_by(
        balances.c.scheme_id, balances.c.member_id, balances.c.name,
    ).having(func.sum(balances.c.units) > Decimal("0"))


def held_scheme_ids(db: Session, user_id: UUID) -> frozenset[UUID]:
    """Distinct schemes with positive units in the signed-in household."""
    members = _held_members(user_id).subquery()
    return frozenset(db.scalars(select(members.c.scheme_id).distinct()))


def held_by(db: Session, user_id: UUID, scheme_ids: Collection[UUID]) -> dict[UUID, list[str]]:
    """Display names of members with positive units, restricted to these funds."""
    if not scheme_ids:
        return {}
    members = _held_members(user_id, scheme_ids).subquery()
    rows = db.execute(select(members).order_by(
        members.c.scheme_id, func.lower(members.c.name), members.c.member_id,
    ))
    result: dict[UUID, list[str]] = {}
    for scheme_id, _, name in rows:
        result.setdefault(scheme_id, []).append(name)
    return result


def resolve_scope(db: Session, user_id: UUID, scope: str) -> HouseholdMember | None:
    if scope == "family":
        return None
    try:
        member = db.get(HouseholdMember, UUID(scope))
    except ValueError:
        raise HTTPException(400, 'scope must be "family" or a household member id.') from None
    if member is None or member.user_id != user_id:
        raise HTTPException(404, "Household member not found.")
    return member
