"""Transactional monthly upserts; publication and owner decisions survive reruns."""
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models.reference import FundScoreV2, Scheme
from app.services.analytics.scheme_universe import canonical_category
from app.services.analytics.scorer_v2.pipeline import FundResult
from app.services.analytics.scorer_v2.qa_hold import decide_status
from app.services.explore.score_config import METHODOLOGY_VERSION


@dataclass
class WriteSummary:
    as_of: date
    rows: int
    published: int
    held: int
    not_scored: dict[str, int]
    held_funds: list[tuple[UUID, Decimal, Decimal]]
    gaps: list[UUID]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def write_month(db: Session, as_of: date, results: list[FundResult], *, dry_run: bool = False) -> WriteSummary:
    with db.no_autoflush:
        previous = {}
        for row in db.scalars(select(FundScoreV2).where(
            FundScoreV2.status == 'PUBLISHED', FundScoreV2.as_of < as_of,
            FundScoreV2.score.is_not(None),
        ).order_by(FundScoreV2.as_of.desc())):
            previous.setdefault(row.scheme_id, row)
        current = {row.scheme_id: row for row in db.scalars(select(FundScoreV2).where(FundScoreV2.as_of == as_of))}
        schemes = {row.id: row for row in db.scalars(select(Scheme).where(Scheme.id.in_([r.scheme_id for r in results])))}
    by_id = {row.scheme_id: row for row in results}
    missing = Counter(row.not_scored_reason or 'too_much_data_missing' for row in results if row.score is None)
    summary = WriteSummary(as_of, 0, 0, 0, dict(missing), [], [])
    clock = _now()
    table = FundScoreV2.__table__
    insert = pg_insert if db.get_bind().dialect.name == 'postgresql' else sqlite_insert
    candidates = dict.fromkeys(list(by_id) + list(previous))
    for identity in candidates:
        result, old, existing = by_id.get(identity), previous.get(identity), current.get(identity)
        protected = existing is not None and (existing.status == 'PUBLISHED' or existing.held_reason == 'owner_kept')
        if protected:
            values = {column.name: getattr(existing, column.name) for column in table.columns}
        elif result is not None and result.score is not None:
            scheme = schemes[identity]
            if scheme.amfi_code is None or scheme.plan_type is None:
                raise ValueError('scored fund requires an AMFI code and known plan')
            status, reason = decide_status(old.score if old is not None else None, result.score)
            values = dict(scheme_id=identity, as_of=as_of, amfi_code=scheme.amfi_code,
                          plan_type=scheme.plan_type.value.upper(), sebi_category=canonical_category(scheme.sebi_category),
                          tier=result.tier, **result.raw, **result.comps, score=result.score,
                          band=result.band, rank=result.rank, peer_count=result.peer_count,
                          flags=result.flags, display_only=result.display_only,
                          status=status, held_reason=reason, published_at=clock if status == 'PUBLISHED' else None,
                          methodology_version=METHODOLOGY_VERSION, computed_at=clock)
        elif old is not None:
            values = {column.name: getattr(old, column.name) for column in table.columns}
            values.update(as_of=as_of, status='HELD', held_reason='data_gap', score=None, band=None, rank=None,
                          published_at=None, computed_at=clock, methodology_version=METHODOLOGY_VERSION)
        else:
            continue
        if existing is not None and not protected:
            def same(column) -> bool:
                value = values.get(column.name)
                if isinstance(value, Decimal):
                    value = value.quantize(Decimal(1).scaleb(-column.type.scale))
                return value == getattr(existing, column.name)
            if all(same(column) for column in table.columns if column.name != 'computed_at'):
                values['computed_at'] = existing.computed_at
        if not dry_run and not protected:
            # The predicate protects owner actions even if they race this run's read.
            statement = insert(table).values(**values)
            statement = statement.on_conflict_do_update(
                index_elements=[table.c.scheme_id, table.c.as_of],
                set_={column.name: getattr(statement.excluded, column.name) for column in table.columns
                      if column.name not in {'scheme_id', 'as_of'}},
                where=(table.c.status != 'PUBLISHED') & or_(table.c.held_reason.is_(None), table.c.held_reason != 'owner_kept'),
            ).returning(*table.columns)
            saved = db.execute(statement).mappings().first()
            if saved is None:
                saved = db.execute(select(table).where(table.c.scheme_id == identity, table.c.as_of == as_of)).mappings().one()
            values = dict(saved)
            if existing is not None:
                db.expire(existing)
        summary.rows += 1
        summary.published += values['status'] == 'PUBLISHED'
        summary.held += values['status'] == 'HELD'
        if values['status'] == 'HELD':
            if values['held_reason'] == 'data_gap':
                summary.gaps.append(identity)
            elif old is not None and values['score'] is not None:
                summary.held_funds.append((identity, old.score, values['score']))
    return summary
