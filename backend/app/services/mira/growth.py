"""Comparable Growth series: the same fund and plan, never another plan's costs."""
from collections.abc import Iterable
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import Scheme


def growth_twins(db: Session, schemes: Iterable[Scheme], *, universe=None) -> dict[UUID, Scheme | None]:
    schemes = list(schemes)
    families = {s.family_key for s in schemes if s.option_kind != 'growth' and s.family_key}
    candidates = (list(universe) if universe is not None else list(db.scalars(select(Scheme).where(
        Scheme.family_key.in_(families), Scheme.option_kind == 'growth')))) if families else []
    by_key = {}
    for s in sorted(candidates, key=lambda s: (not s.is_active, s.amfi_code or '', str(s.id))):
        if s.option_kind == 'growth':
            by_key.setdefault((s.family_key, s.plan_type), s)
    return {s.id: s if s.option_kind == 'growth' else by_key.get((s.family_key, s.plan_type))
            if s.family_key and s.plan_type else None for s in schemes}
