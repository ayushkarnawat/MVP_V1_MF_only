"""Read-only historical replay of fixed suggestion rules over published FundScoreV2 dates."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from statistics import median
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.reference import FundScoreV2, NavHistory, Scheme
from app.services.mira.dates import today_ist

UNAPPLIED_RULES: tuple[str, ...] = (
    'cost_data',
    'fund_size_aum',
    'portfolio_overlap_holdings',
)
_ZERO = Decimal('0')
_MAX_PRICE_AGE_DAYS = 10
_MIN_PEERS = 3


@dataclass(frozen=True)
class ReplayReport:
    from_year: int
    dates_checked: int
    picks_evaluated: int
    beat_middle_1y: int
    total_1y: int
    beat_middle_3y: int
    total_3y: int
    unapplied_rules: tuple[str, ...] = UNAPPLIED_RULES
    skipped_incomplete_1y: int = 0
    skipped_incomplete_3y: int = 0
    skipped_few_peers_1y: int = 0
    skipped_few_peers_3y: int = 0

    @property
    def pct_1y(self) -> Decimal | None:
        if self.total_1y == 0:
            return None
        return (Decimal(self.beat_middle_1y) * Decimal('100') / Decimal(self.total_1y)).quantize(
            Decimal('0.1'), rounding=ROUND_HALF_UP
        )

    @property
    def pct_3y(self) -> Decimal | None:
        if self.total_3y == 0:
            return None
        return (Decimal(self.beat_middle_3y) * Decimal('100') / Decimal(self.total_3y)).quantize(
            Decimal('0.1'), rounding=ROUND_HALF_UP
        )


def _add_years(on: date, years: int) -> date:
    try:
        return on.replace(year=on.year + years)
    except ValueError:
        return on.replace(year=on.year + years, day=28)


def _nav_on_or_before(db: Session, scheme_id: UUID, on: date) -> tuple[date, Decimal] | None:
    row = db.execute(
        select(NavHistory.date, NavHistory.nav)
        .where(NavHistory.scheme_id == scheme_id, NavHistory.date <= on)
        .order_by(NavHistory.date.desc())
        .limit(1)
    ).first()
    return (row[0], row[1]) if row is not None else None


def _nav_return(
    db: Session,
    scheme_id: UUID,
    start: date,
    end: date,
    *,
    today: date,
) -> Decimal | None:
    if end > today:
        return None
    start_row = _nav_on_or_before(db, scheme_id, start)
    end_row = _nav_on_or_before(db, scheme_id, end)
    if start_row is None or end_row is None:
        return None
    d0, v0 = start_row
    d1, v1 = end_row
    if d0 < start - timedelta(days=_MAX_PRICE_AGE_DAYS):
        return None
    if d1 < end - timedelta(days=_MAX_PRICE_AGE_DAYS):
        return None
    if v0 <= _ZERO or v1 <= _ZERO:
        return None
    return (v1 / v0) - Decimal('1')


def replay(db: Session, from_year: int, *, today: date | None = None) -> ReplayReport:
    """Replay picks using only FundScoreV2 (PUBLISHED) and NavHistory known on each score date."""
    as_of_today = today or today_ist()
    score_dates = db.scalars(
        select(FundScoreV2.as_of)
        .where(
            FundScoreV2.status == 'PUBLISHED',
            FundScoreV2.as_of >= date(from_year, 1, 1),
            FundScoreV2.as_of <= as_of_today,
        )
        .distinct()
        .order_by(FundScoreV2.as_of.asc())
    ).all()

    picks_evaluated = 0
    beat_1y = 0
    total_1y = 0
    beat_3y = 0
    total_3y = 0
    skipped_incomplete_1y = 0
    skipped_incomplete_3y = 0
    skipped_few_peers_1y = 0
    skipped_few_peers_3y = 0

    for score_date in score_dates:
        # Latest published score per direct growth scheme on or before score_date.
        rows = db.execute(
            select(FundScoreV2, Scheme)
            .join(Scheme, Scheme.id == FundScoreV2.scheme_id)
            .where(
                FundScoreV2.status == 'PUBLISHED',
                FundScoreV2.as_of <= score_date,
                func.upper(FundScoreV2.plan_type) == 'DIRECT',
                Scheme.option_kind == 'growth',
                FundScoreV2.score.is_not(None),
            )
            .order_by(FundScoreV2.scheme_id, FundScoreV2.as_of.desc())
        ).all()

        latest_by_scheme: dict[UUID, tuple[FundScoreV2, Scheme]] = {}
        for fscore, scheme in rows:
            if scheme.id not in latest_by_scheme:
                latest_by_scheme[scheme.id] = (fscore, scheme)

        # Only schemes with stored NAV within 10 days on or before score_date could be picked that day.
        start_cutoff = score_date - timedelta(days=_MAX_PRICE_AGE_DAYS)
        candidates = [
            (fscore, scheme)
            for fscore, scheme in latest_by_scheme.values()
            if (nav_row := _nav_on_or_before(db, scheme.id, score_date)) is not None and nav_row[0] >= start_cutoff
        ]
        if not candidates:
            continue

        candidates.sort(key=lambda item: (-Decimal(item[0].score), str(item[1].id)))
        top_picks = candidates[:3]

        date_1y = _add_years(score_date, 1)
        date_3y = _add_years(score_date, 3)

        for fscore, scheme in top_picks:
            picks_evaluated += 1
            peers = [
                p_scheme.id
                for p_score, p_scheme in candidates
                if p_score.sebi_category == fscore.sebi_category and p_scheme.id != scheme.id
            ]

            r1 = _nav_return(db, scheme.id, score_date, date_1y, today=as_of_today)
            if r1 is None:
                skipped_incomplete_1y += 1
            else:
                peer_r1 = [
                    r for pid in peers
                    if (r := _nav_return(db, pid, score_date, date_1y, today=as_of_today)) is not None
                ]
                if len(peer_r1) < _MIN_PEERS:
                    skipped_few_peers_1y += 1
                else:
                    total_1y += 1
                    if r1 > Decimal(str(median(peer_r1))):
                        beat_1y += 1

            r3 = _nav_return(db, scheme.id, score_date, date_3y, today=as_of_today)
            if r3 is None:
                skipped_incomplete_3y += 1
            else:
                peer_r3 = [
                    r for pid in peers
                    if (r := _nav_return(db, pid, score_date, date_3y, today=as_of_today)) is not None
                ]
                if len(peer_r3) < _MIN_PEERS:
                    skipped_few_peers_3y += 1
                else:
                    total_3y += 1
                    if r3 > Decimal(str(median(peer_r3))):
                        beat_3y += 1

    return ReplayReport(
        from_year=from_year,
        dates_checked=len(score_dates),
        picks_evaluated=picks_evaluated,
        beat_middle_1y=beat_1y,
        total_1y=total_1y,
        beat_middle_3y=beat_3y,
        total_3y=total_3y,
        unapplied_rules=UNAPPLIED_RULES,
        skipped_incomplete_1y=skipped_incomplete_1y,
        skipped_incomplete_3y=skipped_incomplete_3y,
        skipped_few_peers_1y=skipped_few_peers_1y,
        skipped_few_peers_3y=skipped_few_peers_3y,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description='Replay Mira fixed suggestion rules.')
    parser.add_argument('--from-year', type=int, default=2020)
    args = parser.parse_args()
    with SessionLocal() as db:
        report = replay(db, args.from_year)
    print(f'from_year={report.from_year}')
    print(f'dates_checked={report.dates_checked}')
    print(f'picks_evaluated={report.picks_evaluated}')
    print(f'1y_beat_middle={report.beat_middle_1y}/{report.total_1y} ({report.pct_1y}%)')
    print(f'3y_beat_middle={report.beat_middle_3y}/{report.total_3y} ({report.pct_3y}%)')
    print(f'skipped_incomplete=1y:{report.skipped_incomplete_1y},3y:{report.skipped_incomplete_3y}')
    print(f'skipped_few_peers=1y:{report.skipped_few_peers_1y},3y:{report.skipped_few_peers_3y}')
    print(f'unapplied_rules={",".join(report.unapplied_rules)}')


if __name__ == '__main__':
    main()
