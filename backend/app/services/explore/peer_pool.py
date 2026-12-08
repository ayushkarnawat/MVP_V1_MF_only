"""Reference-data subject resolution and the shared same-plan peer pool."""
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics, Scheme


@dataclass(frozen=True)
class Subject:
    page: Scheme
    basis: ExploreFundMetrics
    via_twin: bool


def resolve_subject(db: Session, scheme_id: UUID) -> Subject | None:
    with db.no_autoflush:
        page = db.get(Scheme, scheme_id)
        if page is None:
            return None
        own = db.get(ExploreFundMetrics, scheme_id)
        if own is not None:
            return Subject(page, own, False)
        if page.family_key is None or page.plan_type is None:
            return None
        twin = db.scalars(select(ExploreFundMetrics).where(
            ExploreFundMetrics.family_key == page.family_key,
            ExploreFundMetrics.plan_type == page.plan_type.value,
            ExploreFundMetrics.option_kind == "growth",
        ).order_by(ExploreFundMetrics.scheme_id).limit(1)).first()
        return Subject(page, twin, True) if twin is not None else None


def pool_for(db: Session, subject_row: ExploreFundMetrics) -> list[ExploreFundMetrics]:
    with db.no_autoflush:
        rows = list(db.scalars(select(ExploreFundMetrics).where(
            ExploreFundMetrics.category_key == subject_row.category_key,
            ExploreFundMetrics.plan_type == subject_row.plan_type,
            ExploreFundMetrics.is_live.is_(True), ExploreFundMetrics.eligibility == "ok",
            ExploreFundMetrics.option_kind == "growth", ExploreFundMetrics.is_index_fund.is_(False),
        ).order_by(ExploreFundMetrics.scheme_id)))
        if not any(row.scheme_id == subject_row.scheme_id for row in rows):
            rows.append(subject_row)
            rows.sort(key=lambda row: row.scheme_id)
        return rows
